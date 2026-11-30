using Vita.Scripting;

namespace Vita.GamemodeTests;

public sealed class AsyncFixtureMode : IAsyncGamemode
{
    public async ValueTask<ModeResult> OnEventAsync(GamemodeEvent e, GamemodeContext context)
    {
        if (e.Room == "storage")
        {
            if (e is PreJoinEvent)
            {
                var current = await context.Storage.GetAsync<int>("counter");
                var next = await context.Storage.PutAsync("counter", (current?.Value ?? 0) + 1,
                    current?.Revision ?? 0);
                if (e.PlayerName == "FailsAfterPut") throw new InvalidDataException("failure after committed put");
                return new(RejectCode: next is null ? "conflict" : "");
            }
            if (e is PlayerJoinedEvent)
            {
                var stale = await context.Storage.PutAsync("counter", 99, 0);
                return new(Logs: [stale is null ? "conflict" : "unexpected_write"]);
            }
            var saved = await context.Storage.GetAsync<int>("counter");
            return new(Logs: [$"counter:{saved?.Value}"]);
        }
        context.Log("info", "async callback", new Dictionary<string, string> { ["type"] = e.Raw.Type });
        if (Environment.GetEnvironmentVariable("VITA_TEST_BEHAVIOR") == "delay")
            await context.DelayAsync(TimeSpan.FromSeconds(5));
        else await context.DelayAsync(TimeSpan.FromMilliseconds(1));
        return e switch
        {
            PreJoinEvent join => new(Logs: [$"pre_join:{join.VisiblePlayers}"]),
            RespawnEvent respawn => new(Logs: [$"respawn:{respawn.SpawnEpoch}"]),
            PlayerJoinedEvent => new(Logs: ["joined"]),
            PlayerLeftEvent => new(Logs: ["left"]),
            _ => new()
        };
    }
}
