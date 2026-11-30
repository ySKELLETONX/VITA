using Vita.Server;

namespace Vita.Gamemodes;

// HUD, menu and notifications drawn on the player's screen by the server script.
public sealed class UiDemo : GameScript
{
    private readonly HashSet<string> _started = new();

    public override Task OnStartAsync()
    {
        Server.Every(TimeSpan.FromSeconds(2), async () =>
        {
            foreach (var p in Server.Players.Where(p => p.Ui.IsOpen("hud")))
                await Safe(p, () => p.Ui.SetTextAsync("hud", "online", $"{Server.InRoom(p.Room).Count()} online"));
        });
        return Task.CompletedTask;
    }
    // The client may announce ui.* before or after joining.
    public override Task OnPlayerJoinedAsync(Player player) => Begin(player);
    public override Task OnCapabilitiesAsync(Player player) => Begin(player);
    public override Task OnPlayerLeftAsync(Player player, string reason)
    {
        _started.Remove(player.Id);
        return Task.CompletedTask;
    }

    private Task Begin(Player player)
    {
        if (!player.Ui.IsAvailable || !_started.Add(player.Id)) return Task.CompletedTask;
        return Safe(player, async () =>
        {
            await player.Ui.ShowAsync(new UiScreen("hud", UiAnchor.BottomLeft, 260)
                .Text("name", player.Name, 18)
                .Text("online", "..."));
            await player.Ui.ShowAsync(Menu());
        });
    }
    private UiScreen Menu() => new UiScreen("menu", UiAnchor.Center, 380, interactive: true, title: "VITA")
        .Text("info", "Enter a message and press Enter.")
        .Input("message", "Message", 40, OnMessage)
        .Button("hello", "Say hello", (p, _) => p.Ui.NotifyAsync($"Hello, {p.Name}!", UiNotice.Success))
        .Button("close", "Close", (p, _) => p.Ui.HideAsync("menu"), "#4a5562");

    private async Task OnMessage(Player player, UiEvent e)
    {
        var text = e.Value.Trim(); // player input: check before using
        if (text.Length == 0) return;
        foreach (var other in Server.InRoom(player.Room).Where(p => p.Ui.IsAvailable))
            await Safe(other, () => other.Ui.NotifyAsync($"{player.Name}: {text}"));
    }
    private async Task Safe(Player player, Func<Task> action)
    {
        try { await action(); }
        catch (CommandException e) { Server.Log($"{player.Name} ui: {e.Code}"); }
    }
}
