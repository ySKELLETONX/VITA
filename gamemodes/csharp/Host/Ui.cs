using System.Globalization;
using System.Text.RegularExpressions;

namespace Vita.Server;

public enum UiAnchor { TopLeft, Top, TopRight, Left, Center, Right, BottomLeft, Bottom, BottomRight }
public enum UiNotice { Info, Success, Warning, Error }
public enum UiEventKind { Click, Submit, Close }

/// <summary>Something the player did on an open screen. Value is the text typed in an input (Submit only).
/// It comes from the player's computer: validate it like any other user input.</summary>
public readonly record struct UiEvent(string Screen, string Element, UiEventKind Kind, string Value);

/// <summary>A panel drawn over the player's game. Elements are stacked vertically, at most 24. The whole
/// definition must fit in 3072 bytes of JSON. Interactive screens take the mouse and keyboard until closed;
/// Esc always closes them.</summary>
public sealed class UiScreen
{
    public const int MaxElements = 24;
    internal sealed record Element(string Type, Dictionary<string, object> Data, Func<Player, UiEvent, Task>? Handler)
    {
        public int MaxLength { get; init; }
    }
    internal readonly Dictionary<string, Element> Elements = new();
    private readonly List<Element> _order = [];
    private Func<Player, Task>? _closed;

    public UiScreen(string id, UiAnchor anchor = UiAnchor.Center, int width = 360, bool interactive = false, string? title = null)
    {
        if (width is < 120 or > 900) throw new ArgumentOutOfRangeException(nameof(width));
        (Id, Anchor, Width, Interactive, Title) = (CheckId(id), anchor, width, interactive, title is null ? null : CheckText(title, 80));
    }
    public string Id { get; }
    public UiAnchor Anchor { get; }
    public int Width { get; }
    public bool Interactive { get; }
    public string? Title { get; }

    /// <summary>size 10 to 40; color "#rrggbb".</summary>
    public UiScreen Text(string id, string text, int size = 16, string? color = null)
    {
        if (size is < 10 or > 40) throw new ArgumentOutOfRangeException(nameof(size));
        return Add("text", id, new() { ["text"] = CheckText(text, 300), ["size"] = size }, color);
    }
    public UiScreen Progress(string id, double value, double max = 100, string? color = null) =>
        Add("progress", id, new() { ["value"] = CheckNumber(value), ["max"] = max > 0 ? CheckNumber(max) : throw new ArgumentOutOfRangeException(nameof(max)) }, color);
    /// <summary>Needs an interactive screen.</summary>
    public UiScreen Button(string id, string text, Func<Player, UiEvent, Task>? onClick = null, string? color = null) =>
        Add("button", id, new() { ["text"] = CheckText(text, 60) }, color, NeedsInteraction(onClick));
    /// <summary>Single line; Enter submits. Needs an interactive screen. Not for passwords: the text is shown.</summary>
    public UiScreen Input(string id, string placeholder = "", int maxLength = 64, Func<Player, UiEvent, Task>? onSubmit = null)
    {
        if (maxLength is < 1 or > 120) throw new ArgumentOutOfRangeException(nameof(maxLength));
        return Add("input", id, new() { ["placeholder"] = placeholder.Length == 0 ? "" : CheckText(placeholder, 60), ["max_length"] = maxLength },
            null, NeedsInteraction(onSubmit), maxLength);
    }
    /// <summary>The player closed the screen (Esc). Not called for HideAsync.</summary>
    public UiScreen OnClosed(Func<Player, Task> handler) { _closed = handler; return this; }

    private Func<Player, UiEvent, Task>? NeedsInteraction(Func<Player, UiEvent, Task>? handler) =>
        Interactive ? handler : throw new InvalidOperationException("buttons and inputs need interactive: true");
    private UiScreen Add(string type, string id, Dictionary<string, object> data, string? color,
        Func<Player, UiEvent, Task>? handler = null, int maxLength = 0)
    {
        if (_order.Count >= MaxElements) throw new InvalidOperationException("too many elements");
        data["type"] = type;
        data["id"] = CheckId(id);
        if (color is not null) data["color"] = CheckColor(color);
        var element = new Element(type, data, handler) { MaxLength = maxLength };
        if (!Elements.TryAdd(id, element)) throw new ArgumentException($"duplicate element id: {id}");
        _order.Add(element);
        return this;
    }
    internal object Frame()
    {
        var f = new Dictionary<string, object>
        {
            ["id"] = Id, ["anchor"] = Anchor.ToString(), ["width"] = Width, ["interactive"] = Interactive,
            ["elements"] = _order.Select(e => e.Data).ToArray()
        };
        if (Title is not null) f["title"] = Title;
        return f;
    }
    // Only events this screen can really produce are accepted.
    internal bool Accepts(UiEvent e) => e.Kind switch
    {
        UiEventKind.Close => Interactive && e.Element == "" && e.Value == "",
        UiEventKind.Click => e.Value == "" && Elements.TryGetValue(e.Element, out var b) && b.Type == "button",
        UiEventKind.Submit => Elements.TryGetValue(e.Element, out var i) && i.Type == "input" &&
            new StringInfo(e.Value).LengthInTextElements <= i.MaxLength && !e.Value.Any(char.IsControl),
        _ => false
    };
    internal Task Run(Player player, UiEvent e) => e.Kind == UiEventKind.Close
        ? _closed?.Invoke(player) ?? Task.CompletedTask
        : Elements[e.Element].Handler?.Invoke(player, e) ?? Task.CompletedTask;

    internal static string CheckId(string id) => Regex.IsMatch(id, "^[a-z0-9_-]{1,32}\\z", RegexOptions.CultureInvariant)
        ? id : throw new ArgumentException("ids use 1 to 32 of a-z 0-9 _ -", nameof(id));
    internal static string CheckText(string text, int max) =>
        text.Length > 0 && text.Length <= max && !text.Any(c => char.IsControl(c) && c != '\n')
            ? text : throw new ArgumentException($"text must have 1 to {max} characters and no control characters", nameof(text));
    internal static string CheckColor(string color) => Regex.IsMatch(color, "^#[0-9a-fA-F]{6}\\z", RegexOptions.CultureInvariant)
        ? color : throw new ArgumentException("color must be #rrggbb", nameof(color));
    internal static double CheckNumber(double v) => double.IsFinite(v) && Math.Abs(v) <= 1e9 ? v : throw new ArgumentOutOfRangeException(nameof(v));
}

/// <summary>Screens on one player's game. Needs an adapter with the ui.* operations (Player.Supports("ui.show")).</summary>
public sealed class PlayerUi
{
    private readonly Player _player;
    internal readonly Dictionary<string, UiScreen> Open = new();
    internal PlayerUi(Player player) => _player = player;

    public bool IsAvailable => _player.Supports("ui.show");
    public bool IsOpen(string screenId) => Open.ContainsKey(screenId);

    /// <summary>Shows the screen, replacing one with the same id.</summary>
    public async Task ShowAsync(UiScreen screen)
    {
        // Registered first: the player may click before the result frame arrives.
        var previous = Open.GetValueOrDefault(screen.Id);
        Open[screen.Id] = screen;
        try { await _player.CommandAsync("ui.show", screen.Frame()); }
        catch (CommandException)
        {
            if (Open.GetValueOrDefault(screen.Id) == screen)
            {
                if (previous is null) Open.Remove(screen.Id); else Open[screen.Id] = previous;
            }
            throw;
        }
    }
    public Task SetTextAsync(string screenId, string elementId, string text) =>
        Update(screenId, elementId, ["text", "button"], "text", UiScreen.CheckText(text, 300));
    public Task SetProgressAsync(string screenId, string elementId, double value) =>
        Update(screenId, elementId, ["progress"], "value", UiScreen.CheckNumber(value));
    private Task Update(string screenId, string elementId, string[] types, string field, object value)
    {
        if (!Open.TryGetValue(screenId, out var s) || !s.Elements.TryGetValue(elementId, out var e) || !types.Contains(e.Type))
            return Task.FromException(new CommandException("unknown_element"));
        return _player.CommandAsync("ui.update", new Dictionary<string, object> { ["screen"] = screenId, ["element"] = elementId, [field] = value });
    }
    public async Task HideAsync(string screenId)
    {
        Open.Remove(screenId);
        await _player.CommandAsync("ui.hide", new { id = screenId });
    }
    public async Task ClearAsync()
    {
        Open.Clear();
        await _player.CommandAsync("ui.clear");
    }
    /// <summary>Temporary message in the corner; seconds 1 to 30.</summary>
    public Task NotifyAsync(string text, UiNotice kind = UiNotice.Info, double seconds = 5) =>
        _player.CommandAsync("ui.notify", new { text = UiScreen.CheckText(text, 200), kind = kind.ToString().ToLowerInvariant(), seconds = Math.Clamp(seconds, 1, 30) });
}
