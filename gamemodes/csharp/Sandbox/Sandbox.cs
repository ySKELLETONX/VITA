using Vita.Server;

namespace Vita.Gamemodes;

// Example persistent script: memory, timers, storage, messages and game commands.
public sealed class Sandbox : GameScript
{
    private readonly Dictionary<string, int> _violations = new(); // survives across events
    private int _joins;

    public override async Task OnStartAsync()
    {
        _joins = (await Server.Storage("global").GetAsync<int>("joins"))?.Value ?? 0;
        Server.Log($"sandbox started, {_joins} joins so far");
        Server.Every(TimeSpan.FromMinutes(5), async () =>
        {
            foreach (var room in Server.Players.Select(p => p.Room).Distinct())
                await Server.BroadcastAsync(room, $"{Server.InRoom(room).Count()} players online.");
        });
    }
    public override ValueTask<JoinDecision> OnPreJoinAsync(JoinRequest request) =>
        new(request.VisiblePlayers >= request.Capacity ? JoinDecision.Deny("room_full") : JoinDecision.Accept);

    public override async Task OnPlayerJoinedAsync(Player player)
    {
        _joins++;
        await SaveJoins();
        try
        {
            await player.SendMessageAsync($"Welcome, {player.Name}! Visit number {_joins}.");
            // Only adapters that announced the operation are asked to run it.
            if (player.Supports("player.state")) Server.Log($"{player.Name} state: {await player.GetStateAsync()}");
        }
        catch (CommandException e) { Server.Log($"{player.Name}: {e.Code}"); }
    }
    public override Task OnPlayerLeftAsync(Player player, string reason)
    {
        _violations.Remove(player.Id);
        Server.Log($"{player.Name} left {player.Room}: {reason}");
        return Task.CompletedTask;
    }
    public override async Task OnPoseViolationAsync(Player player, PoseViolation v)
    {
        var count = _violations[player.Id] = _violations.GetValueOrDefault(player.Id) + 1;
        Server.Log($"{player.Name} moved {v.Distance:F0} (allowed {v.Allowed:F0}), violation {count}");
        if (v.Rejected && player.Supports("player.teleport") && player.Pose is { } last) await player.TeleportAsync(last);
    }
    private async Task SaveJoins()
    {
        var store = Server.Storage("global");
        for (var i = 0; i < 4; i++)
        {
            var current = await store.GetAsync<int>("joins");
            if (await store.PutAsync("joins", Math.Max(_joins, current?.Value ?? 0), current?.Revision ?? 0) is not null) return;
        }
    }
}
