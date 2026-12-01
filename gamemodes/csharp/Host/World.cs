using System.Text;
using System.Text.Json;

namespace Vita.Server;

/// <summary>Shared clock. Scale is game seconds per real second (30 = one game minute every two seconds).</summary>
public readonly record struct RoomTime(double Seconds, double Scale = 30, bool Frozen = false)
{
    public static RoomTime At(int hour, int minute = 0, double scale = 30, bool frozen = false) => new(hour * 3600 + minute * 60, scale, frozen);
    public int Hour => (int)(Seconds / 3600);
    public int Minute => (int)(Seconds % 3600 / 60);
}
/// <summary>Shared=true: one client per group of players simulates the ambient traffic and the others
/// receive it. Shared=false: each client has its own cars, at the same density.</summary>
public readonly record struct Traffic(bool Enabled, double Density = 1, double Parked = 1, bool Shared = false);
public readonly record struct Pedestrians(double Density, double Scenario = 1);
public enum PoliceMode { Game, Off, Capped }
/// <summary>Off: no wanted level. Capped: never above MaxLevel. Game: untouched.</summary>
public readonly record struct Police(PoliceMode Mode, int MaxLevel = 6);
public readonly record struct Wind(double Speed, double Direction);
/// <summary>Hides a map object for everyone in the room. Model is the game's 64-bit hash.</summary>
public readonly record struct HiddenObject(ulong Model, Vector3 Position, float Radius = 1);

public static class GameHash
{
    /// <summary>32-bit name hash: weather types, weapons, loadouts.</summary>
    public static uint Joaat(string name)
    {
        uint h = 0;
        foreach (var b in Encoding.UTF8.GetBytes(Lower(name)))
        {
            h += b;
            h += h << 10;
            h ^= h >> 6;
        }
        h += h << 3;
        h ^= h >> 11;
        return h + (h << 15);
    }
    /// <summary>64-bit model hash: low half of MurmurHash3 x64 128, seed 0, of the lower-case name.</summary>
    public static ulong Model(string name)
    {
        const ulong C1 = 0x87C37B91114253D5, C2 = 0x4CF5AD432745937F;
        static ulong Mix(ulong k) { k ^= k >> 33; k *= 0xFF51AFD7ED558CCD; k ^= k >> 33; k *= 0xC4CEB9FE1A85EC53; return k ^ (k >> 33); }
        static ulong Rot(ulong x, int r) => (x << r) | (x >> (64 - r));
        var d = Encoding.UTF8.GetBytes(Lower(name));
        ulong h1 = 0, h2 = 0;
        var blocks = d.Length / 16;
        for (var i = 0; i < blocks; i++)
        {
            var k1 = BitConverter.ToUInt64(d, i * 16);
            var k2 = BitConverter.ToUInt64(d, i * 16 + 8);
            h1 ^= Rot(k1 * C1, 31) * C2;
            h1 = (Rot(h1, 27) + h2) * 5 + 0x52DCE729;
            h2 ^= Rot(k2 * C2, 33) * C1;
            h2 = (Rot(h2, 31) + h1) * 5 + 0x38495AB5;
        }
        ulong t1 = 0, t2 = 0;
        for (var i = blocks * 16; i < d.Length; i++)
        {
            var n = i - blocks * 16;
            if (n < 8) t1 |= (ulong)d[i] << (n * 8);
            else t2 |= (ulong)d[i] << ((n - 8) * 8);
        }
        h2 ^= Rot(t2 * C2, 33) * C1;
        h1 ^= Rot(t1 * C1, 31) * C2;
        h1 ^= (ulong)d.Length;
        h2 ^= (ulong)d.Length;
        h1 += h2;
        h2 += h1;
        return Mix(h1) + Mix(h2);
    }
    private static string Lower(string s) => string.Concat(s.Select(c => c is >= 'A' and <= 'Z' ? (char)(c + 32) : c));
}

/// <summary>
/// Shared world of a room: every client of protocol v8 applies the same state, including players who join
/// later. The server does not verify that a client applied it. Settings left null stay under the game's control.
/// </summary>
public sealed class RoomWorld
{
    private readonly Host _host;
    internal RoomWorld(Host host, string name) => (_host, Name) = (host, name);
    public string Name { get; }
    private Task<JsonElement> Op(string op, object args) => _host.Request(new { t = "world", room = Name, op, args });
    private Task Set(string key, object? value) => Op("set", new Dictionary<string, object?> { [key] = value });

    public Task SetTimeAsync(RoomTime? time) => Set("time", time is { } t ? new { seconds = t.Seconds, scale = t.Scale, frozen = t.Frozen } : null);
    public async Task<RoomTime?> GetTimeAsync()
    {
        var t = (await GetSettingsAsync()).GetProperty("time");
        return t.ValueKind == JsonValueKind.Null ? null : new RoomTime(t.GetProperty("seconds").GetDouble(),
            t.GetProperty("scale").GetDouble(), t.GetProperty("frozen").GetBoolean());
    }
    /// <summary>The name is hashed here, e.g. "sunny", "fog", "hurricane". Null returns the weather to the game.</summary>
    public Task SetWeatherAsync(string? type, TimeSpan transition = default) => SetWeatherAsync(type is null ? null : GameHash.Joaat(type), transition);
    public Task SetWeatherAsync(uint? type, TimeSpan transition = default) =>
        Set("weather", type is { } h ? new { type = $"{h:x8}", transition_ms = (long)transition.TotalMilliseconds } : null);
    public Task SetWindAsync(Wind? wind) => Set("wind", wind is { } w ? new { speed = w.Speed, direction = w.Direction } : null);
    public Task SetTrafficAsync(Traffic? traffic) =>
        Set("traffic", traffic is { } t ? new { enabled = t.Enabled, density = t.Density, parked = t.Parked, shared = t.Shared } : null);
    public Task SetPedestriansAsync(Pedestrians? p) => Set("pedestrians", p is { } v ? new { density = v.Density, scenario = v.Scenario } : null);
    public Task SetPoliceAsync(Police? police) =>
        Set("police", police is { } p ? new { mode = p.Mode.ToString().ToLowerInvariant(), max_level = p.MaxLevel } : null);
    /// <summary>Replaces the whole list (up to 64).</summary>
    public Task SetHiddenObjectsAsync(params HiddenObject[] objects) => Set("hidden", objects.Select(o =>
        new { model = $"{o.Model:x16}", position = ServerEntity.Vec(o.Position), radius = o.Radius }).ToArray());
    /// <summary>Off unless set: players cannot hurt each other.</summary>
    public Task SetPvpAsync(bool? enabled) => Set("combat", enabled is { } v ? new { pvp = v } : null);
    public Task<JsonElement> GetSettingsAsync() => Op("get", new { });

    /// <summary>One-off: removes ambient vehicles and/or pedestrians. Returns how many clients were asked.</summary>
    public async Task<int> ClearAreaAsync(Vector3 center, float radius, bool vehicles = true, bool pedestrians = true)
    {
        var kinds = new List<string>();
        if (vehicles) kinds.Add("vehicles");
        if (pedestrians) kinds.Add("pedestrians");
        return (await Op("clear_area", new { x = center.X, y = center.Y, z = center.Z, radius, kinds })).GetInt32();
    }

    /// <summary>With no model, each client uses its own character's model.</summary>
    public Task<ServerEntity> CreateNpcAsync(Pose at, ulong? model = null, int health = 200, bool flees = false) =>
        Create(new { kind = "npc", model = Hex(model), position = Vec(at), heading = at.Heading, health, reaction = flees ? "flee" : "none" });
    public Task<ServerEntity> CreateVehicleAsync(ulong model, Pose at, int health = 1000) =>
        Create(new { kind = "vehicle", model = Hex(model), position = Vec(at), heading = at.Heading, health });
    public Task<ServerEntity> CreateObjectAsync(ulong model, Pose at, bool collision = true) =>
        Create(new { kind = "object", model = Hex(model), position = Vec(at), heading = at.Heading, collision });
    public ServerEntity Entity(long id) => new(this, id);
    public async Task<ServerEntity[]> GetEntitiesAsync() =>
        (await Op("entity.list", new { })).EnumerateArray().Select(e => new ServerEntity(this, e.GetInt64())).ToArray();

    private async Task<ServerEntity> Create(object args) => new(this, (await Op("entity.create", args)).GetProperty("id").GetInt64());
    internal Task<JsonElement> EntityOp(string op, object args) => Op(op, args);
    private static string? Hex(ulong? model) => model is { } m ? $"{m:x16}" : null;
    private static object Vec(Pose p) => new { x = p.X, y = p.Y, z = p.Z };
}

public sealed record EntityState(string Kind, Pose Pose, int Health, bool Dead, string? OwnerId, bool Ambient);

/// <summary>An NPC, vehicle or object that exists for the whole room. One nearby client simulates it (the owner)
/// and the server moves ownership when that client leaves or someone else is clearly closer.</summary>
public sealed class ServerEntity
{
    internal ServerEntity(RoomWorld world, long id) => (World, Id) = (world, id);
    public RoomWorld World { get; }
    public long Id { get; }
    internal static object Vec(Vector3 v) => new { x = v.X, y = v.Y, z = v.Z };
    private Task Patch(object patch) => World.EntityOp("entity.update", new { id = Id, patch });

    public Task MoveAsync(Pose to) => Patch(new { position = new { x = to.X, y = to.Y, z = to.Z }, heading = to.Heading });
    public Task SetVisibleAsync(bool visible) => Patch(new { visible });
    public Task SetCollisionAsync(bool collision) => Patch(new { collision });
    public Task SetFrozenAsync(bool frozen) => Patch(new { frozen });
    public Task SetInvincibleAsync(bool invincible) => Patch(new { invincible });
    /// <summary>0 kills it on every client.</summary>
    public Task SetHealthAsync(int health) => Patch(new { health });
    /// <summary>Flees from whoever damages it; the task is the same on every client.</summary>
    public Task SetFleesAsync(bool flees) => Patch(new { reaction = flees ? "flee" : "none" });
    public Task DamageAsync(int amount) => World.EntityOp("entity.damage", new { id = Id, amount });
    public Task DeleteAsync() => World.EntityOp("entity.delete", new { id = Id });

    public Task StandAsync() => Task_(new { type = "stand" });
    /// <summary>speed: 1 walk, 2 run, 3 sprint. Straight line.</summary>
    public Task GoToAsync(Vector3 to, float speed = 1) => Task_(new { type = "go_to", to = Vec(to), speed });
    public Task TurnAsync(float degrees) => Task_(new { type = "heading", degrees });
    public Task FollowAsync(Player player, float speed = 1) => Task_(new { type = "follow", player = player.Id, speed });
    public Task FleeAsync(Vector3 from, float speed = 2) => Task_(new { type = "flee", from = Vec(from), speed });
    /// <summary>Vehicles: the owner's game drives it around.</summary>
    public Task DriveAsync(float speed = 12) => Task_(new { type = "drive_wander", speed });
    private Task Task_(object task) => Patch(new { task });

    public async Task<EntityState> GetStateAsync()
    {
        var e = await World.EntityOp("entity.get", new { id = Id });
        var p = e.GetProperty("position");
        var q = e.GetProperty("rotation");
        double x = q[0].GetDouble(), y = q[1].GetDouble(), z = q[2].GetDouble(), w = q[3].GetDouble();
        var heading = -Math.Atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z)) * 180 / Math.PI;
        return new(e.GetProperty("kind").GetString()!, new(p.GetProperty("x").GetDouble(), p.GetProperty("y").GetDouble(),
            p.GetProperty("z").GetDouble(), heading), e.GetProperty("health").GetInt32(), e.GetProperty("dead").GetBoolean(),
            e.GetProperty("owner").GetString(), e.GetProperty("ambient").GetBoolean());
    }
}

/// <summary>Kind: created, deleted, died, damaged, task_done or owner_changed. PlayerId is the attacker or the
/// new owner, when there is one.</summary>
public sealed record EntityEvent(ServerEntity Entity, string Kind, string? PlayerId, int Amount);
