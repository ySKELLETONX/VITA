using Vita.Server;

namespace Vita.Gamemodes;

// Example of the shared world (protocol v8): the first player to arrive starts a short tour, and
// everyone who joins meanwhile sees the same clock, weather, people, cars and objects.
public sealed class WorldDemo : GameScript
{
    private readonly HashSet<string> _running = new();

    public override async Task OnStartAsync()
    {
        Server.Log("world demo started");
        await Task.CompletedTask;
    }
    public override async Task OnEntityEventAsync(EntityEvent e)
    {
        Server.Log($"entity {e.Entity.Id} {e.Kind} amount={e.Amount} player={e.PlayerId}");
        if (e.Kind == "died") await Server.BroadcastAsync(e.Entity.World.Name, $"Entity {e.Entity.Id} died.");
    }
    public override async Task OnPlayerJoinedAsync(Player p)
    {
        if (!_running.Add(p.Room)) return;
        try { await Tour(p); }
        catch (CommandException e) { Server.Log($"tour stopped: {e.Code}"); }
        finally { _running.Remove(p.Room); }
    }

    private async Task Tour(Player p)
    {
        var world = Server.World(p.Room);
        while (p.Pose is null && p.Connected) await Task.Delay(200);
        if (p.Pose is not { } at) return;
        Server.Log($"tour at {at.X:F1} {at.Y:F1} {at.Z:F1}");
        await world.SetPoliceAsync(new Police(PoliceMode.Off));
        await world.SetTimeAsync(RoomTime.At(18, 0, scale: 60));
        await world.SetWeatherAsync("fog");
        await world.SetWindAsync(new Wind(6, 90));
        await world.SetTrafficAsync(new Traffic(true, Density: 0.5, Parked: 0.5));
        await world.SetPedestriansAsync(new Pedestrians(0.5));

        // x/y offsets from the player; heights are the player's own (flat ground expected).
        Pose Near(double dx, double dy) => new(at.X + dx, at.Y + dy, at.Z, at.Heading);
        var barrel = await world.CreateObjectAsync(GameHash.Model("prop_am_barrel_metal_01a"), new(at.X + 4, at.Y, at.Z - 0.9, 0));
        var dog = await world.CreateNpcAsync(Near(6, 3), GameHash.Model("crm_dog_carolinastray_m_00"), health: 100, flees: true);
        var guard = await world.CreateNpcAsync(Near(5, -3), health: 200);
        var car = await world.CreateVehicleAsync(GameHash.Model("akane"), Near(12, 0));
        await Task.Delay(15000);

        await guard.GoToAsync(new((float)at.X + 2, (float)at.Y - 8, (float)at.Z));
        await barrel.MoveAsync(new(at.X + 4, at.Y + 4, at.Z - 0.9, 45));
        await dog.DamageAsync(20); // flees on every client
        await Task.Delay(10000);

        await car.DriveAsync(10);
        await barrel.SetVisibleAsync(false);
        await barrel.SetCollisionAsync(false);
        await world.SetWeatherAsync("sunny", TimeSpan.FromSeconds(15));
        await Task.Delay(20000);

        await guard.SetHealthAsync(0); // dies on every client
        await barrel.SetVisibleAsync(true);
        await world.SetTimeAsync(RoomTime.At(9, 30, frozen: true));
        await Task.Delay(15000);

        foreach (var e in new[] { barrel, dog, guard, car })
            try { await e.DeleteAsync(); } catch (CommandException) { }
        await world.SetTimeAsync(null);
        await world.SetWeatherAsync((string?)null);
        await world.SetWindAsync(null);
        await world.SetTrafficAsync(null);
        await world.SetPedestriansAsync(null);
        await world.SetPoliceAsync(null);
        Server.Log("tour finished");
    }
}
