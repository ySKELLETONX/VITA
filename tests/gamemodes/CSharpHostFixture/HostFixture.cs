using Vita.Server;

namespace Vita.Tests;

// Driven by tests/gamemodes/script-host.test.mjs: the player's name selects the scenario.
public sealed class HostFixture : GameScript
{
    private int _joins;
    private bool _started;
    private ServerEntity? _npc;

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
            case "World":
                var world = Server.World(p.Room);
                try
                {
                    await world.SetTimeAsync(RoomTime.At(18, 30, frozen: true));
                    await world.SetWeatherAsync("sunny", TimeSpan.FromSeconds(5));
                    await world.SetPoliceAsync(new Police(PoliceMode.Capped, 2));
                    await world.SetTrafficAsync(new Traffic(false));
                    await world.SetHiddenObjectsAsync(new HiddenObject(GameHash.Model("airbus"), new(1, 2, 3)));
                    var now = await world.GetTimeAsync();
                    _npc = await world.CreateNpcAsync(new(1, 2, 3, 90), health: 100, flees: true);
                    var box = await world.CreateObjectAsync(GameHash.Model("216cstreamer"), new(4, 5, 6, 0));
                    await box.SetCollisionAsync(false);
                    await _npc.GoToAsync(new(9, 9, 9));
                    var cleared = await world.ClearAreaAsync(new(0, 0, 0), 50, pedestrians: false);
                    var npc1 = await _npc.GetStateAsync();
                    await p.SendMessageAsync($"{now!.Value.Hour}:{now.Value.Minute} {npc1.Kind} {npc1.Health} {npc1.Pose.Heading:F0} {cleared} {(await world.GetEntitiesAsync()).Length}");
                    await box.DeleteAsync();
                    await world.CreateVehicleAsync(0, new(1e9, 0, 0, 0));
                }
                catch (CommandException e) { await p.SendMessageAsync($"error={e.Code}"); }
                break;
            case "Hog":
                try { var hog = new List<byte[]>(); for (;;) { var block = new byte[8 << 20]; Array.Fill(block, (byte)1); hog.Add(block); } }
                catch (OutOfMemoryException) { Environment.Exit(4); }
                break;
            case "Kick": await p.KickAsync(); break;
            case "Crash": Environment.Exit(3); break;
            case "Natives":
                try
                {
                    var coords = await p.CallNativeAsync("GET_ENTITY_COORDS", NativeArg.LocalPed, true);
                    var car = await p.CallNativeAsync(NativeHash.PED.GET_VEHICLE_PED_IS_USING, NativeArg.LocalPed, false);
                    var ground = await p.CallNativeAsync("get_ground_z_and_normal_for_3d_coord", coords.AsVector3, NativeArg.Out, NativeArg.Out);
                    await p.CallNativeAsync("SET_VEHICLE_FORWARD_SPEED", car.AsEntity, 8, false);
                    await p.SendMessageAsync($"{(int)coords.AsVector3.X} {car.AsEntity.Id} {ground.AsBool} {ground.Outs.Count}");
                }
                catch (CommandException e) { await p.SendMessageAsync($"error={e.Code}"); }
                List<string> said = [];
                foreach (var (name, args) in new (string, object?[])[] { ("PAUSE_CLOCK", [true]), ("NO_SUCH_NATIVE", []), ("GET_POSIX_TIME", []),
                             ("GET_ENTITY_HEALTH", [1]), ("GET_ENTITY_HEALTH", []), ("SET_VEHICLE_FIXED", [NativeArg.LocalPed]), ("SET_TIME_SCALE", [float.NaN]) })
                    try { await p.CallNativeAsync(name, args); }
                    catch (CommandException e) { said.Add(e.Code); }
                    catch (ArgumentException) { said.Add("argument"); }
                await p.SendMessageAsync(string.Join(",", said));
                break;
            case "Commander" or "Silent" or "Legacy":
                try
                {
                    var state = await p.GetStateAsync();
                    await p.SendMessageAsync($"health={state.Health} x={state.Pose.X}");
                    var npc = await p.CreateNpcAsync(new(1, 2, 3, 90));
                    await npc.DamageAsync(5);
                    var native = await p.CallNativeAsync(NativeHash.ENTITY.GET_ENTITY_HEALTH, npc);
                    await p.SendMessageAsync($"npc={npc.Handle} native={native.AsInt}");
                    await p.CreateVehicleAsync(7, default);
                }
                catch (CommandException e) { await p.SendMessageAsync($"error={e.Code}"); }
                break;
        }
    }
    public override async Task OnEntityEventAsync(EntityEvent e)
    {
        if (e.Entity.Id != _npc?.Id || e.Kind is "created" or "owner_changed") return;
        foreach (var p in Server.InRoom(e.Entity.World.Name)) await p.SendMessageAsync($"{e.Kind} {e.Amount} by={Server.Find(e.PlayerId ?? "")?.Name}");
    }
    public override Task OnPoseViolationAsync(Player p, PoseViolation v) =>
        p.SendMessageAsync($"violation rejected={v.Rejected}");
}
