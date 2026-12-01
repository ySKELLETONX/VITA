using Vita.Server;

namespace Vita.Gamemodes;

public sealed record Character(Pose Pose, int Health, int Visits, double Meters);

// Example of characters that survive a restart: place, health and totals of every identified player,
// by nickname. Guests play, but nothing of theirs is kept: anyone could use the same nickname.
public sealed class Characters : GameScript
{
    private sealed class Live { public Pose? Last; public double Meters; public int Visits; public int Health = -1; public bool Placed; }
    private readonly Dictionary<string, Live> _live = new();

    public override Task OnStartAsync()
    {
        Server.Every(TimeSpan.FromSeconds(10), async () =>
        {
            foreach (var p in Server.Players) await Save(p, readHealth: true);
        });
        Server.Every(TimeSpan.FromMilliseconds(500), () =>
        {
            foreach (var p in Server.Players) Track(p);
            return Task.CompletedTask;
        });
        return Task.CompletedTask;
    }
    public override async Task OnPlayerJoinedAsync(Player player)
    {
        var live = _live[player.Id] = new();
        if (!player.Identified) { live.Placed = true; await player.SendMessageAsync("Guest: nothing will be saved."); return; }
        var saved = (await Server.Storage("characters").GetAsync<Character>(player.StorageKey))?.Value;
        live.Visits = (saved?.Visits ?? 0) + 1;
        live.Meters = saved?.Meters ?? 0;
        await player.SendMessageAsync($"Visit {live.Visits}, {live.Meters:F0} m so far.");
        if (saved is not null)
        {
            try
            {
                if (player.Supports("player.teleport")) await player.TeleportAsync(saved.Pose);
                // A saved death is not repeated on arrival.
                if (saved.Health > 0 && player.Supports("player.set_health")) await player.SetHealthAsync(saved.Health);
            }
            catch (CommandException e) { Server.Log($"{player.Name}: not restored: {e.Code}"); }
        }
        live.Placed = true; // until here the arrival point would overwrite the saved place
        await Save(player, readHealth: false);
    }
    public override async Task OnPlayerLeftAsync(Player player, string reason)
    {
        await Save(player, readHealth: false);
        _live.Remove(player.Id);
    }
    private void Track(Player p)
    {
        if (!_live.TryGetValue(p.Id, out var live) || !live.Placed || p.Pose is not { } now) return;
        // Jumps (teleport, respawn) are not distance walked.
        if (live.Last is { } last && last.DistanceTo(now) is > 0.05 and < 60 and var d) live.Meters += d;
        live.Last = now;
    }
    private async Task Save(Player p, bool readHealth)
    {
        if (!p.Identified || !_live.TryGetValue(p.Id, out var live) || !live.Placed || p.Pose is not { } pose) return;
        if (readHealth && p.Supports("player.state"))
            try { live.Health = (await p.GetStateAsync()).Health; } catch (CommandException) { }
        var store = Server.Storage("characters");
        for (var i = 0; i < 3; i++)
        {
            var old = await store.GetAsync<Character>(p.StorageKey);
            var value = new Character(pose, live.Health >= 0 ? live.Health : old?.Value?.Health ?? 0, live.Visits, live.Meters);
            if (await store.PutAsync(p.StorageKey, value, old?.Revision ?? 0) is not null) return;
        }
    }
}
