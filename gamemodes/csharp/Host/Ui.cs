using System.Globalization;
using System.Text.RegularExpressions;

namespace Vita.Server;

public enum UiAnchor { TopLeft, Top, TopRight, Left, Center, Right, BottomLeft, Bottom, BottomRight }
public enum UiNotice { Info, Success, Warning, Error }
/// <summary>The game's own message types. Toast: card at the top right, queued by the game. Ticker: lines on the right,
/// stacked. Help: box at the top left. Big: large text at the top centre. Badge: label at the top centre. Alert: red
/// label at the top centre. Corner: line at the bottom right. Panel: takes the bottom third and dims the game.
/// Notice: white label at the top centre. Score: "+amount text" near the middle of the screen.</summary>
public enum HudStyle { Toast, Ticker, Help, Big, Badge, Alert, Corner, Panel, Notice, Score }
/// <summary>Gamepad buttons the game can show on a prompt.</summary>
public enum HudButton { A, B, X, Y, Lt, Rt, Up, Down, Left, Right }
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

internal interface INativeUi
{
    string Id { get; }
    bool Accepts(UiEvent e);
    Task Run(Player player, UiEvent e);
}

/// <summary>A button prompt drawn by the game. holdMs 0 is a tap; otherwise 100 to 10000. The button also keeps its normal
/// function in the game.</summary>
public sealed class HudPrompt : INativeUi
{
    private readonly Func<Player, Task>? _onPress;
    public HudPrompt(string id, HudButton button, string text, Func<Player, Task>? onPress = null, int holdMs = 0)
    {
        if (holdMs != 0 && holdMs is < 100 or > 10000) throw new ArgumentOutOfRangeException(nameof(holdMs));
        if (id.StartsWith("menu-", StringComparison.Ordinal)) throw new ArgumentException("ids starting with menu- are reserved", nameof(id));
        (Id, Button, Text, HoldMs, _onPress) = (UiScreen.CheckId(id), button, UiScreen.CheckText(text, 60), holdMs, onPress);
    }
    public string Id { get; }
    public HudButton Button { get; }
    public string Text { get; }
    public int HoldMs { get; }
    bool INativeUi.Accepts(UiEvent e) => e.Kind == UiEventKind.Click && e.Element == "prompt" && e.Value == "";
    Task INativeUi.Run(Player player, UiEvent e) => _onPress?.Invoke(player) ?? Task.CompletedTask;
}

/// <summary>A list drawn in the game's help box and driven by the D-pad: up and down move, right selects, B closes.
/// It stays open after a selection. One at a time per player; 1 to 32 items.</summary>
public sealed class HudMenu : INativeUi
{
    public const int MaxItems = 32;
    private readonly Dictionary<string, Func<Player, Task>?> _handlers = new();
    private readonly List<object> _items = [];
    private Func<Player, Task>? _closed;
    private Dictionary<string, string> _labels = new();

    public HudMenu(string id, string title) => (Id, Title) = (UiScreen.CheckId(id), UiScreen.CheckText(title, 40));
    public string Id { get; }
    public string Title { get; }
    public HudMenu Item(string id, string text, Func<Player, Task>? onSelect = null)
    {
        if (_items.Count >= MaxItems) throw new InvalidOperationException("too many items");
        if (!_handlers.TryAdd(UiScreen.CheckId(id), onSelect)) throw new ArgumentException($"duplicate item id: {id}");
        _items.Add(new { id, text = UiScreen.CheckText(text, 40) });
        return this;
    }
    /// <summary>Texts of the four prompts, up to 30 characters.</summary>
    public HudMenu Labels(string up = "Previous", string down = "Next", string select = "Select", string close = "Close")
    {
        _labels = new() { ["up"] = UiScreen.CheckText(up, 30), ["down"] = UiScreen.CheckText(down, 30),
            ["right"] = UiScreen.CheckText(select, 30), ["b"] = UiScreen.CheckText(close, 30) };
        return this;
    }
    /// <summary>The player closed it. Not called for HideMenuAsync.</summary>
    public HudMenu OnClosed(Func<Player, Task> handler) { _closed = handler; return this; }
    internal object Frame() => _items.Count == 0 ? throw new InvalidOperationException("a menu needs items")
        : new { id = Id, title = Title, items = _items, labels = _labels };
    bool INativeUi.Accepts(UiEvent e) => e.Value == "" &&
        (e.Kind == UiEventKind.Close ? e.Element == "" : e.Kind == UiEventKind.Click && _handlers.ContainsKey(e.Element));
    Task INativeUi.Run(Player player, UiEvent e) => e.Kind == UiEventKind.Close
        ? _closed?.Invoke(player) ?? Task.CompletedTask
        : _handlers[e.Element]?.Invoke(player) ?? Task.CompletedTask;
}

/// <summary>Screens on one player's game. Needs an adapter with the ui.* operations (Player.Supports("ui.show")).</summary>
public sealed class PlayerUi
{
    private readonly Player _player;
    internal readonly Dictionary<string, UiScreen> Open = new();
    internal readonly Dictionary<string, INativeUi> Native = new();
    internal PlayerUi(Player player) => _player = player;

    public bool IsAvailable => _player.Supports("ui.show");
    /// <summary>The client can show NotifyAsync. Does not depend on the overlay window used by screens.</summary>
    public bool CanNotify => _player.Supports("ui.notify");
    public bool IsOpen(string screenId) => Open.ContainsKey(screenId);

    /// <summary>Shows the screen, replacing one with the same id.</summary>
    public async Task ShowAsync(UiScreen screen)
    {
        if (Native.ContainsKey(screen.Id)) throw new ArgumentException($"id in use: {screen.Id}");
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
        Native.Clear();
        await _player.CommandAsync("ui.clear");
    }
    /// <summary>The client can show MessageAsync and SpinnerAsync.</summary>
    public bool CanMessage => _player.Supports("ui.message");
    public bool CanPrompt => _player.Supports("ui.prompt");
    public bool CanMenu => _player.Supports("ui.menu");
    /// <summary>A message drawn by the game's own HUD; seconds 1 to 30. text up to 300 characters, with line breaks on Help
    /// and Panel. title (up to 80) is for Toast, Big and Panel; detail (up to 80) for Big and Score; icon, the name of a game
    /// texture such as contact_default, for Toast; color (#rrggbb, of the text) for Toast, Ticker, Help, Corner, Panel and
    /// Score; amount is required by Score. Returns an id for CancelMessageAsync.</summary>
    public async Task<int> MessageAsync(HudStyle style, string text, string? title = null, string? detail = null, double seconds = 5,
        string? icon = null, string? color = null, int? amount = null)
    {
        if (icon is not null && style != HudStyle.Toast) throw new ArgumentException($"{style} has no icon", nameof(icon));
        if (color is not null && style is HudStyle.Big or HudStyle.Badge or HudStyle.Alert or HudStyle.Notice) throw new ArgumentException($"{style} has no color", nameof(color));
        if ((amount is not null) != (style == HudStyle.Score)) throw new ArgumentException("amount is for Score", nameof(amount));
        if (amount is { } n && Math.Abs((long)n) > 999_999_999) throw new ArgumentOutOfRangeException(nameof(amount));
        if (title is not null && style is not (HudStyle.Toast or HudStyle.Big or HudStyle.Panel)) throw new ArgumentException($"{style} has no title", nameof(title));
        if (detail is not null && style is not (HudStyle.Big or HudStyle.Score)) throw new ArgumentException($"{style} has no detail", nameof(detail));
        var f = new Dictionary<string, object> { ["style"] = style.ToString().ToLowerInvariant(), ["text"] = UiScreen.CheckText(text, 300), ["seconds"] = Math.Clamp(seconds, 1, 30) };
        if (title is not null) f["title"] = UiScreen.CheckText(title, 80);
        if (detail is not null) f["detail"] = UiScreen.CheckText(detail, 80);
        if (icon is not null) f["icon"] = CheckName(icon);
        if (color is not null) f["color"] = UiScreen.CheckColor(color);
        if (amount is { } a) f["amount"] = a;
        return (await _player.CommandAsync("ui.message", f)).GetProperty("id").GetInt32();
    }
    /// <summary>Removes a message still shown or queued.</summary>
    public Task CancelMessageAsync(HudStyle style, int id) =>
        _player.CommandAsync("ui.message_cancel", new { style = style.ToString().ToLowerInvariant(), id });
    internal static string CheckName(string name) => Regex.IsMatch(name, "^[a-z0-9_]{1,64}\\z", RegexOptions.CultureInvariant)
        ? name : throw new ArgumentException("names use 1 to 64 of a-z 0-9 _", nameof(name));

    private async Task ShowNativeAsync(INativeUi ui, string op, object frame)
    {
        if (Open.ContainsKey(ui.Id)) throw new ArgumentException($"id in use: {ui.Id}");
        var previous = Native.GetValueOrDefault(ui.Id);
        Native[ui.Id] = ui;
        try { await _player.CommandAsync(op, frame); }
        catch (CommandException)
        {
            if (Native.GetValueOrDefault(ui.Id) == ui)
            {
                if (previous is null) Native.Remove(ui.Id); else Native[ui.Id] = previous;
            }
            throw;
        }
    }
    /// <summary>Shows a button prompt, replacing one with the same id. Up to 8, counting the four of a menu.</summary>
    public Task ShowPromptAsync(HudPrompt prompt) => ShowNativeAsync(prompt, "ui.prompt",
        new { id = prompt.Id, text = prompt.Text, button = prompt.Button.ToString().ToLowerInvariant(), hold = prompt.HoldMs });
    public async Task HidePromptAsync(string id)
    {
        Native.Remove(id);
        await _player.CommandAsync("ui.prompt_hide", new { id });
    }
    /// <summary>Opens a menu, closing the one that was open.</summary>
    public Task ShowMenuAsync(HudMenu menu)
    {
        foreach (var other in Native.Values.OfType<HudMenu>().Where(m => m.Id != menu.Id).ToList()) Native.Remove(other.Id);
        return ShowNativeAsync(menu, "ui.menu", menu.Frame());
    }
    public async Task HideMenuAsync()
    {
        foreach (var menu in Native.Values.OfType<HudMenu>().ToList()) Native.Remove(menu.Id);
        await _player.CommandAsync("ui.menu_hide");
    }
    /// <summary>The game's busy spinner, bottom right, until HideSpinnerAsync. text up to 60 characters.</summary>
    public Task SpinnerAsync(string text) => _player.CommandAsync("ui.spinner", new { text = UiScreen.CheckText(text, 60) });
    public Task HideSpinnerAsync() => _player.CommandAsync("ui.spinner", new { text = "" });
    /// <summary>Temporary message on the game's own HUD, where it shows objectives; seconds 1 to 30. One at a time:
    /// a new message replaces the previous one. The game draws every kind the same way.</summary>
    public Task NotifyAsync(string text, UiNotice kind = UiNotice.Info, double seconds = 5) =>
        _player.CommandAsync("ui.notify", new { text = UiScreen.CheckText(text, 200), kind = kind.ToString().ToLowerInvariant(), seconds = Math.Clamp(seconds, 1, 30) });
}

public enum BlipStyle { Friendly, Objective, Companion, Mission, Neutral }

/// <summary>An icon on one player's map. At most 64 per player.</summary>
public sealed class Blip
{
    private readonly Player _player;
    internal Blip(Player player, long handle) => (_player, Handle) = (player, handle);
    public long Handle { get; }
    public Task MoveAsync(Pose to) => UpdateAsync(new() { ["x"] = to.X, ["y"] = to.Y, ["z"] = to.Z });
    public Task SetNameAsync(string name) => UpdateAsync(Look(new(), name, null, null));
    public Task SetSpriteAsync(string sprite) => UpdateAsync(Look(new(), null, sprite, null));
    public Task SetScaleAsync(float scale) => UpdateAsync(Look(new(), null, null, scale));
    public Task DeleteAsync() => _player.CommandAsync("blip.delete", new { handle = Handle });

    private Task UpdateAsync(Dictionary<string, object> f)
    {
        f["handle"] = Handle;
        return _player.CommandAsync("blip.update", f);
    }
    internal static string Name(BlipStyle style) => style.ToString().ToLowerInvariant();
    internal static Dictionary<string, object> Look(Dictionary<string, object> f, string? name, string? sprite, float? scale)
    {
        if (name is not null) f["name"] = UiScreen.CheckText(name, 60);
        if (sprite is not null) f["sprite"] = PlayerUi.CheckName(sprite);
        if (scale is { } s) f["scale"] = s is >= 0.1f and <= 5 ? s : throw new ArgumentOutOfRangeException(nameof(scale));
        return f;
    }
}
