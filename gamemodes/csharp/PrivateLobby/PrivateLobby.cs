using Vita.Scripting;

namespace Vita.Gamemodes;

public sealed class PrivateLobby : IGamemode, IAsyncGamemode
{
    public ValueTask<ModeResult> OnEventAsync(GamemodeEvent e, GamemodeContext context)
    {
        context.CancellationToken.ThrowIfCancellationRequested();
        var selected = GamemodeConfiguration.ReadChoice("VITA_CSHARP_MODE", "private", "private", "freeroam");
        return selected == "freeroam"
            ? new FreeRoam().OnEventAsync(e, context)
            : ValueTask.FromResult(OnEvent(e.Raw));
    }

    public ModeResult OnEvent(Event e) => e.Type switch
    {
        "pre_join" when e.Room != "lobby" => new("room_closed"),
        "pre_join" when e.RoomCount >= Math.Min(e.RoomCapacity, 4) => new("room_full"),
        "player_joined" => new(Logs: [$"{e.PlayerName} joined {e.Room}"])
            { Messages = [new(e.PlayerId, $"Welcome to {e.Room}, {e.PlayerName}!")] },
        "player_left" => new(Logs: [$"{e.PlayerName} left {e.Room}: {e.LeaveReason}"]),
        "respawn" => new(Logs: [$"{e.PlayerName} respawned: epoch {e.SpawnEpoch}, seq {e.RespawnSeq}"])
            { Messages = [new(e.PlayerId, "Respawned at the airport.")] },
        _ => new()
    };
}
