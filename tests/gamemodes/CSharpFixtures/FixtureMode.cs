using Vita.Scripting;

namespace Vita.GamemodeTests;

public sealed class FixtureMode : IGamemode
{
    public ModeResult OnEvent(Event e)
    {
        switch (Environment.GetEnvironmentVariable("VITA_TEST_BEHAVIOR"))
        {
            case "throw": throw new InvalidOperationException("fixture exception");
            case "sleep": Thread.Sleep(3000); break;
            case "invalid_reject": return new("bad-code");
            case "too_many_logs": return new(Logs: Enumerable.Repeat("x", 9).ToArray());
            case "large_output": return new(Logs: Enumerable.Repeat(new string('\\', 256), 8).ToArray());
            case "pollute": Console.WriteLine("accidental plugin output"); break;
            case "invalid_message": return new() { Messages = [new(e.PlayerId, "bad\nline")] };
            case "admission_message": return new() { Messages = [new("00000000-0000-4000-8000-000000000001", "hello")] };
        }
        return e.Type == "pre_join" ? new() : new(Logs: [$"handled:{e.Type}:{e.PlayerName}"]);
    }
}
