using Vita.Scripting;

namespace Vita.Gamemodes;

// Respawn itself belongs to the client/server protocol; this handler observes
// its notification and can send text to the affected v6 player.
public sealed class FreeRoam : IAsyncGamemode
{
    public async ValueTask<ModeResult> OnEventAsync(GamemodeEvent e, GamemodeContext context)
    {
        context.CancellationToken.ThrowIfCancellationRequested();
        var limit = GamemodeConfiguration.ReadInt("VITA_FREEROAM_MAX_PLAYERS", 16, 1, 32);
        // A timer is scoped to this invocation; no state survives the worker.
        await context.DelayAsync(TimeSpan.FromMilliseconds(1));
        return e switch
        {
            PreJoinEvent join when join.Room != "freeroam" => new("room_closed"),
            PreJoinEvent join when join.VisiblePlayers >= Math.Min(join.RoomCapacity, limit) => new("room_full"),
            PreJoinEvent => new(),
            PlayerJoinedEvent joined => LogEvent(context, "joined", joined.PlayerName,
                $"{joined.PlayerName} joined {joined.Room}", joined.PlayerId,
                $"Welcome to {joined.Room}, {joined.PlayerName}!"),
            PlayerLeftEvent left => LogEvent(context, "left", left.PlayerName,
                $"{left.PlayerName} left {left.Room}: {left.Reason}"),
            RespawnEvent respawn => LogEvent(context, "respawn", respawn.PlayerName,
                $"{respawn.PlayerName} respawned: epoch {respawn.SpawnEpoch}, seq {respawn.Sequence}",
                respawn.PlayerId, "Respawned at the airport."),
            _ => new()
        };
    }

    private static ModeResult LogEvent(GamemodeContext context, string action, string playerName, string message,
        string? recipient = null, string? text = null)
    {
        context.Log("info", "freeroam event", new Dictionary<string, string>
        {
            ["action"] = action,
            ["player"] = playerName
        });
        return new(Logs: [message]) { Messages = recipient is null ? [] : [new(recipient, text!)] };
    }
}
