using Vita.Server;

namespace Vita.Tests;

// Driven by tests/gamemodes/script-host.test.mjs: the player's name selects the scenario.
public sealed class HostFixture : GameScript
{
    private int _joins;
    private bool _started;

    public override async Task OnStartAsync()
    {
        await Task.Delay(50);
        _started = true;
        Server.Log($"fixture players={Server.Players.Count}");
    }
    public override async ValueTask<JoinDecision> OnPreJoinAsync(JoinRequest r)
    {
        if (r.Name == "Hang") await Task.Delay(10000);
        if (r.Name == "Throw") throw new InvalidOperationException("boom");
        return r.Name == "Banned" ? JoinDecision.Deny("banned") : JoinDecision.Accept;
    }
    public override async Task OnPlayerJoinedAsync(Player p)
    {
        if (!_started) throw new InvalidOperationException("event before OnStart");
        _joins++;
        switch (p.Name)
        {
            case "Memory": await p.SendMessageAsync($"joins={_joins}"); break;
            case "Timer":
                var n = 0;
                IDisposable? timer = null;
                timer = Server.Every(TimeSpan.FromMilliseconds(50), async () =>
                {
                    if (++n == 3) timer!.Dispose();
                    await p.SendMessageAsync($"tick {n}");
                });
                break;
            case "Storage":
                var s = Server.Storage("room:test");
                var first = await s.PutAsync("k", 41, 0);
                var conflict = await s.PutAsync("k", 1, 0);
                var second = await s.PutAsync("k", 42, first!.Value);
                var read = await s.GetAsync<int>("k");
                var missing = await s.GetAsync<int>("none");
                await p.SendMessageAsync($"{first} {conflict is null} {second} {read!.Value} {missing is null} {Server.IsStorageDurable}");
                break;
            case "Ui":
                var menu = new UiScreen("menu", interactive: true, title: "Loja")
                    .Text("saldo", "Saldo: 10", 20, "#ffcc00").Progress("vida", 80)
                    .Input("nome", "Nome", 5, (who, e) => who.SendMessageAsync($"submit {e.Value}"))
                    .Button("buy", "Comprar", (who, e) => who.SendMessageAsync($"click {e.Element}"))
                    .OnClosed(who => who.SendMessageAsync($"closed open={who.Ui.IsOpen("menu")}"));
                try
                {
                    await p.Ui.ShowAsync(menu);
                    await p.Ui.SetTextAsync("menu", "saldo", "Saldo: 5");
                    await p.Ui.SetProgressAsync("menu", "vida", 40);
                    await p.Ui.NotifyAsync("Oi", UiNotice.Success, 2);
                    await p.SendMessageAsync("shown");
                    await p.Ui.SetTextAsync("menu", "vida", "x");
                }
                catch (CommandException e) { await p.SendMessageAsync($"error={e.Code} open={p.Ui.IsOpen("menu")}"); }
                break;
            case "Kick": await p.KickAsync(); break;
            case "Crash": Environment.Exit(3); break;
            case "Commander" or "Silent" or "Legacy":
                try
                {
                    var state = await p.GetStateAsync();
                    await p.SendMessageAsync($"health={state.Health} x={state.Pose.X}");
                    var npc = await p.CreateNpcAsync(new(1, 2, 3, 90));
                    await npc.DamageAsync(5);
                    var native = await p.CallNativeAsync(0x742054ea53d89812, NativeArg.Entity(npc), 5, 1.5f, new Vector3(1, 2, 3), true);
                    await p.SendMessageAsync($"npc={npc.Handle} native={native.AsInt}");
                    await p.CreateVehicleAsync(7, default);
                }
                catch (CommandException e) { await p.SendMessageAsync($"error={e.Code}"); }
                break;
        }
    }
    public override Task OnPoseViolationAsync(Player p, PoseViolation v) =>
        p.SendMessageAsync($"violation rejected={v.Rejected}");
}
