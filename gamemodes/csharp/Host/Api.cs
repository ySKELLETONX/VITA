using System.Text.Json;

namespace Vita.Server;

/// <summary>World units and degrees, as reported by the player's game.</summary>
public readonly record struct Pose(double X, double Y, double Z, double Heading)
{
    public double DistanceTo(Pose o) => Math.Sqrt((X - o.X) * (X - o.X) + (Y - o.Y) * (Y - o.Y) + (Z - o.Z) * (Z - o.Z));
}
public readonly record struct Vector3(float X, float Y, float Z);
public readonly record struct JoinRequest(string Room, string Name, int VisiblePlayers, int Capacity);
public readonly record struct JoinDecision(bool Allow, string Reason)
{
    public static JoinDecision Accept => new(true, "");
    public static JoinDecision Deny(string reason) => new(false, reason);
}
/// <summary>A reported pose the server considers implausible. Rejected is true only under VITA_POSE_POLICY=enforce.</summary>
public readonly record struct PoseViolation(double Distance, double Allowed, bool Rejected);
public sealed record StoredValue<T>(T? Value, long Revision);
public sealed record PlayerGameState(Pose Pose, int Health);
/// <summary>Content and telemetry entries the game has active. Ids are hashes; names are not known.</summary>
public sealed record MissionState(string[] ActiveContent, string[][] Telemetry);

/// <summary>
/// A command that did not take effect. Code is one of: unsupported (the player's adapter has no such
/// operation), unknown_player, player_left, timeout (outcome unknown), busy, too_large, invalid_command,
/// not_delivered, host_stopping, or an adapter code such as game_rejected or invalid_handle.
/// </summary>
public sealed class CommandException(string code) : Exception(code)
{
    public string Code { get; } = code;
}

/// <summary>Base class of a server script. Exactly one public, concrete subclass per assembly.
/// The instance lives as long as the host; handlers and timers run one at a time (interleaving only at await).</summary>
public abstract class GameScript
{
    public ServerApi Server { get; internal set; } = null!;
    public virtual Task OnStartAsync() => Task.CompletedTask;
    public virtual Task OnStopAsync() => Task.CompletedTask;
    public virtual ValueTask<JoinDecision> OnPreJoinAsync(JoinRequest request) => new(JoinDecision.Accept);
    public virtual Task OnPlayerJoinedAsync(Player player) => Task.CompletedTask;
    public virtual Task OnPlayerLeftAsync(Player player, string reason) => Task.CompletedTask;
    public virtual Task OnRespawnAsync(Player player, long sequence, uint spawnEpoch) => Task.CompletedTask;
    public virtual Task OnPoseViolationAsync(Player player, PoseViolation violation) => Task.CompletedTask;
    /// <summary>The player's adapter announced (or changed) what it can run.</summary>
    public virtual Task OnCapabilitiesAsync(Player player) => Task.CompletedTask;
    /// <summary>Every accepted UI event, after the element's own handler.</summary>
    public virtual Task OnUiEventAsync(Player player, UiEvent e) => Task.CompletedTask;
    /// <summary>A player hit another one (only in rooms with PvP). The victim's own game applies it.</summary>
    public virtual Task OnPlayerDamageAsync(Player victim, Player? attacker, int amount) => Task.CompletedTask;
    /// <summary>Something happened to an entity of a room's shared world.</summary>
    public virtual Task OnEntityEventAsync(EntityEvent e) => Task.CompletedTask;
}

public sealed class ServerApi
{
    private readonly Host _host;
    internal ServerApi(Host host) => _host = host;
    public IReadOnlyCollection<Player> Players => _host.PlayerList();
    public Player? Find(string playerId) => _host.FindPlayer(playerId);
    public IEnumerable<Player> InRoom(string room) => Players.Where(p => p.Room == room);
    public Task BroadcastAsync(string room, string text) =>
        Task.WhenAll(InRoom(room).Select(async p => { try { await p.SendMessageAsync(text); } catch (CommandException) { } }));
    /// <summary>Shared world of a room (clients of protocol v8).</summary>
    public RoomWorld World(string room) => new(_host, room);
    public void Log(string text) => _host.Log(text);
    public IDisposable Every(TimeSpan period, Func<Task> callback) => _host.Timer(period, callback, true);
    public IDisposable After(TimeSpan delay, Func<Task> callback) => _host.Timer(delay, callback, false);
    /// <summary>Durable with SQLite; transient with VITA_STORAGE=memory.</summary>
    public StorageApi Storage(string scope) => new(_host, scope);
    public bool IsStorageDurable => _host.StorageKind == "sqlite";
}

public sealed class StorageApi
{
    private readonly Host _host;
    private readonly string _scope;
    internal StorageApi(Host host, string scope) => (_host, _scope) = (host, scope);
    public async Task<StoredValue<T>?> GetAsync<T>(string key)
    {
        var r = await _host.Request(new { t = "storage_get", scope = _scope, key });
        return r.ValueKind == JsonValueKind.Null ? null
            : new(r.GetProperty("value").Deserialize<T>(Host.Json), r.GetProperty("revision").GetInt64());
    }
    /// <summary>Revision 0 creates only. Returns the new revision, or null on conflict (reread and retry).</summary>
    public async Task<long?> PutAsync<T>(string key, T value, long revision)
    {
        try { return (await _host.Request(new { t = "storage_put", scope = _scope, key, value, revision })).GetProperty("revision").GetInt64(); }
        catch (CommandException e) when (e.Code == "conflict") { return null; }
    }
}

public sealed class Player
{
    private readonly Host _host;
    internal Player(Host host, string id, string name, string room) => (_host, Id, Name, Room, Ui) = (host, id, name, room, new PlayerUi(this));
    public PlayerUi Ui { get; }
    public string Id { get; }
    public string Name { get; }
    public string Room { get; }
    public bool Connected { get; internal set; } = true;
    /// <summary>Proved to own the nickname (VITA_ACCOUNTS). Keep durable data only for identified players.</summary>
    public bool Identified { get; internal set; }
    /// <summary>Storage key of the nickname: the same for "Ana", "ANA" and " ana ".</summary>
    public string StorageKey => Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(System.Text.Encoding.UTF8.GetBytes(Normalize(Name))))[..32].ToLowerInvariant();
    private static string Normalize(string name) => string.Join(' ', name.Split(new[] { ' ', '\t' }, StringSplitOptions.RemoveEmptyEntries).Select(w =>
        string.Concat(w.Select(c => c is >= 'A' and <= 'Z' ? (char)(c + 32) : c))));
    /// <summary>Last pose accepted by the server (5 Hz). Reported by the client, not simulated by the server.</summary>
    public Pose? Pose { get; internal set; }
    public IReadOnlySet<string> Operations { get; internal set; } = new HashSet<string>();
    public bool Supports(string operation) => Operations.Contains(operation);

    public Task SendMessageAsync(string text) => _host.Request(new { t = "message", player = Id, text });
    public Task KickAsync() => _host.Request(new { t = "kick", player = Id });

    /// <summary>Run any adapter operation on this player's game.</summary>
    public Task<JsonElement> CommandAsync(string op, object? args = null) =>
        _host.Request(new { t = "command", player = Id, op, args = args ?? new { } });

    public Task TeleportAsync(Pose to) => CommandAsync("player.teleport", new { x = to.X, y = to.Y, z = to.Z, heading = to.Heading });
    public async Task<PlayerGameState> GetStateAsync() => Read<PlayerGameState>(await CommandAsync("player.state"));
    public Task SetHealthAsync(int health) => CommandAsync("player.set_health", new { health });
    public Task DamageAsync(int amount) => CommandAsync("player.damage", new { amount });
    public async Task<MissionState> GetMissionsAsync() => Read<MissionState>(await CommandAsync("mission.state"));

    /// <summary>Creates an NPC in this player's game only; other players do not see it (RoomWorld.CreateNpcAsync
    /// does that). With no model the player's own is used; GameHash.Model gives the hash of a model's name.</summary>
    public async Task<Npc> CreateNpcAsync(Pose at, ulong? model = null)
    {
        var r = await CommandAsync("npc.create", new { model = model is { } m ? $"0x{m:x16}" : null, x = at.X, y = at.Y, z = at.Z, heading = at.Heading });
        return new(this, r.GetProperty("handle").GetInt64());
    }
    /// <summary>Creates a vehicle in this player's game only. The model is the game's 64-bit hash; the game
    /// loads it when needed (wrong_model_type when it is not a vehicle).</summary>
    public async Task<Vehicle> CreateVehicleAsync(ulong modelHash, Pose at)
    {
        var r = await CommandAsync("vehicle.create", new { model = $"0x{modelHash:x16}", x = at.X, y = at.Y, z = at.Z, heading = at.Heading });
        return new(this, r.GetProperty("handle").GetInt64());
    }
    /// <summary>Puts an icon on this player's map only, removed when the player leaves. Style sets its color and look; sprite
    /// is the name of a game icon, such as blip_car; name appears on the map.</summary>
    public async Task<Blip> CreateBlipAsync(BlipStyle style, Pose at, string? name = null, string? sprite = null, float? scale = null)
    {
        var r = await CommandAsync("blip.create", Blip.Look(new() { ["style"] = Blip.Name(style), ["x"] = at.X, ["y"] = at.Y, ["z"] = at.Z }, name, sprite, scale));
        return new(this, r.GetProperty("handle").GetInt64());
    }
    /// <summary>
    /// Calls a script native of the supported build by its hash (NativeHash) in this player's game. Arguments are
    /// checked against NativeInfo: a mismatch throws ArgumentException, and a native the bridge never runs throws
    /// CommandException (needs_script_thread, unsupported_native, known_crash). Even a right call can crash that
    /// player's game; adapters expose this only when started with --allow-natives.
    /// </summary>
    public async Task<NativeResult> CallNativeAsync(ulong hash, params object?[] args)
    {
        var native = NativeInfo.Find(hash) ?? throw new CommandException("unknown_native");
        return NativeResult.Read(native, await CommandAsync("native.call", new { hash = $"0x{hash:x16}", args = native.Encode(args) }));
    }
    /// <summary>By name, such as "GET_ENTITY_HEALTH".</summary>
    public Task<NativeResult> CallNativeAsync(string name, params object?[] args) =>
        CallNativeAsync(NativeInfo.Find(name)?.Hash ?? throw new CommandException("unknown_native"), args);

    internal static T Read<T>(JsonElement e) => e.Deserialize<T>(Host.Json) ?? throw new CommandException("invalid_result");
}

public abstract class GameEntity
{
    protected GameEntity(Player owner, long handle) => (Owner, Handle) = (owner, handle);
    public Player Owner { get; }
    /// <summary>Valid only for Owner's current game session.</summary>
    public long Handle { get; }
    protected Task<JsonElement> Run(string op, object args) => Owner.CommandAsync(op, args);
    public async Task<int> GetHealthAsync() => (await Run("entity.get_health", new { handle = Handle })).GetInt32();
    public Task SetHealthAsync(int health) => Run("entity.set_health", new { handle = Handle, health });
    public Task DeleteAsync() => Run("entity.delete", new { handle = Handle });
}
public sealed class Npc : GameEntity
{
    internal Npc(Player owner, long handle) : base(owner, handle) { }
    /// <summary>speed: 1 walk, 2 run, 3 sprint. Straight line: does not path around obstacles.</summary>
    public Task GoToAsync(Vector3 to, float speed = 1) => Run("npc.go_to", new { handle = Handle, x = to.X, y = to.Y, z = to.Z, speed });
    public Task StandStillAsync() => Run("npc.stand", new { handle = Handle });
    public Task SetHeadingAsync(float degrees) => Run("npc.heading", new { handle = Handle, heading = degrees });
    public Task DamageAsync(int amount) => Run("npc.damage", new { handle = Handle, amount });
    /// <summary>Gives the NPC one of the game's weapon collections, such as "LO_MISSION_DEFAULT_PISTOL". Replaces what it carries.</summary>
    public Task GiveWeaponsAsync(string collection) => Run("npc.weapon", new { handle = Handle, collection = (long)GameHash.Joaat(collection) });
}
public sealed class Vehicle : GameEntity
{
    internal Vehicle(Player owner, long handle) : base(owner, handle) { }
    /// <summary>Puts the owner directly in a free seat (0 = driver).</summary>
    public Task SeatOwnerAsync(int seat = 0) => Run("vehicle.seat", new { handle = Handle, seat });
}
