using System.Globalization;
using System.Text.Json;

namespace Vita.Server;

/// <summary>What is known about a script native of build e95020b2: types read from the game's code, names from
/// ScriptHook VI (CC BY 4.0). Likely is what static analysis suggests about an unnamed one, such as
/// "SET_VEHICLE_*; about VEHICLE". See docs/developers/natives.html for purpose and evidence.</summary>
public sealed record NativeInfo(ulong Hash, string? Name, string? Namespace, string? Confidence, string Types, string Returns,
    IReadOnlyList<string> Parameters, string? Refusal, string? Likely)
{
    private static readonly Lazy<(Dictionary<ulong, NativeInfo> ByHash, Dictionary<string, NativeInfo> ByName)> Catalog = new(Load);

    /// <summary>All natives of the build (about 6,800).</summary>
    public static IReadOnlyCollection<NativeInfo> All => Catalog.Value.ByHash.Values;
    public static NativeInfo? Find(ulong hash) => Catalog.Value.ByHash.GetValueOrDefault(hash);
    /// <summary>By name, such as "GET_ENTITY_HEALTH"; a leading underscore and the case do not matter.</summary>
    public static NativeInfo? Find(string name) => Catalog.Value.ByName.GetValueOrDefault(Key(name));
    /// <summary>The bridge can run it: no script thread, structure or script string involved, and it fits.</summary>
    public bool Callable => Refusal is null;

    /// <summary>Such as "GET_ENTITY_COORDS(Entity entity, bool alive) : Vector3".</summary>
    public string Signature => $"{Name ?? $"0x{Hash:x16}"}({string.Join(", ", Types.Select((t, i) => $"{Word(t)} {Parameters[i]}"))}) : {Word(Returns[0])}";

    private static string Key(string name) => name.TrimStart('_').ToUpperInvariant();
    private static string Word(char t) => t switch
    {
        'i' => "int", 'h' => "hash", 'b' => "bool", 'f' => "float", 'q' => "long", 'v' => "Vector3", 'P' => "Ped", 'V' => "Vehicle",
        'O' => "Object", 'E' => "Entity", 'I' => "out int", 'H' => "out hash", 'B' => "out bool", 'F' => "out float",
        'W' => "out Vector3", 's' => "string", 'n' => "void", _ => "struct"
    };

    /// <summary>Checks the arguments here, before anything reaches a game.</summary>
    internal object[] Encode(object?[] args)
    {
        if (Refusal is not null) throw new CommandException(Refusal);
        if (args.Length != Types.Length) throw new ArgumentException($"{Signature} takes {Types.Length} arguments, not {args.Length}");
        return args.Select((a, i) => NativeArg.Encode(Types[i], a) ??
            throw new ArgumentException($"{Signature}: {a?.GetType().Name ?? "null"} does not fit {Word(Types[i])} {Parameters[i]}")).ToArray();
    }

    private static (Dictionary<ulong, NativeInfo>, Dictionary<string, NativeInfo>) Load()
    {
        using var stream = typeof(NativeInfo).Assembly.GetManifestResourceStream("native_catalog.json")
            ?? throw new InvalidOperationException("native catalog missing");
        using var json = JsonDocument.Parse(stream);
        var levels = json.RootElement.GetProperty("levels").EnumerateArray().Select(l => l.GetString()!).ToArray();
        Dictionary<ulong, NativeInfo> hashes = [];
        Dictionary<string, NativeInfo> names = [];
        foreach (var p in json.RootElement.GetProperty("natives").EnumerateObject())
        {
            var v = p.Value;
            var (types, returns, flags) = (v[4].GetString()!, v[5].GetString()!, v[6].GetInt32());
            var refusal = (flags & 1) != 0 ? "needs_script_thread" : (flags & 2) != 0 ? "known_crash" :
                types.IndexOfAny(['p', 's', 'A']) >= 0 || returns is "X" or "A" ? "unsupported_native" :
                types.Length > 12 || types.Sum(t => "vPVOE".Contains(t) ? 16 : 8) > 104 ? "too_large" : null;
            NativeInfo n = new(ulong.Parse(p.Name, NumberStyles.HexNumber), v[1].GetString(), v[2].GetString(),
                v[3].ValueKind == JsonValueKind.Number ? levels[v[3].GetInt32()] : null, types, returns,
                v[7].EnumerateArray().Select(x => x.GetString()!).ToArray(), refusal, v[8].GetString());
            hashes[n.Hash] = n;
            if (n.Name is not null) names.TryAdd(Key(n.Name), n);
        }
        return (hashes, names);
    }
}

/// <summary>An entity returned by a native, usable only as an argument, only in that player's current session.
/// The bridge keeps the last 256; an older one fails with invalid_handle.</summary>
public readonly record struct NativeRef(long Id)
{
    public bool IsNull => Id == 0;
}

/// <summary>A native's answer. Outs are the output parameters, in order: int, uint, float or Vector3.</summary>
public sealed record NativeResult(ulong Raw, Vector3 AsVector3, NativeRef AsEntity, IReadOnlyList<object> Outs)
{
    public int AsInt => unchecked((int)Raw);
    public uint AsHash => unchecked((uint)Raw);
    public long AsLong => unchecked((long)Raw);
    public bool AsBool => (uint)Raw != 0;
    public float AsFloat => BitConverter.Int32BitsToSingle(unchecked((int)Raw));

    internal static NativeResult Read(NativeInfo native, JsonElement e)
    {
        try
        {
            if (e.ValueKind != JsonValueKind.Object) throw new CommandException("invalid_result");
            ulong raw = e.TryGetProperty("raw", out var r) ? ulong.Parse(r.GetString()!, NumberStyles.HexNumber) : 0;
            var vector = e.TryGetProperty("vec", out var v) ? Vector(v) : default;
            NativeRef entity = new(e.TryGetProperty("ref", out var id) ? id.GetInt64() : 0);
            var types = native.Types.Where(t => "IHBFW".Contains(t)).ToArray();
            var outs = e.TryGetProperty("out", out var o) ? o.EnumerateArray().ToArray() : [];
            if (outs.Length != types.Length) throw new CommandException("invalid_result");
            return new(raw, vector, entity, types.Select((t, i) => t switch
            {
                'F' => outs[i].GetSingle(), 'W' => Vector(outs[i]), 'H' => outs[i].GetUInt32(), _ => (object)outs[i].GetInt32()
            }).ToArray());
        }
        catch (Exception x) when (x is InvalidOperationException or FormatException or OverflowException or ArgumentNullException or IndexOutOfRangeException)
        {
            throw new CommandException("invalid_result");
        }
    }
    private static Vector3 Vector(JsonElement v) => new(v[0].GetSingle(), v[1].GetSingle(), v[2].GetSingle());
}

/// <summary>Arguments that are not plain values. int, uint, long, ulong, bool, float, Vector3, NativeRef and entities of
/// this player (Npc, Vehicle) can be passed directly.</summary>
public sealed record NativeArg
{
    private NativeArg(string kind) => Kind = kind;
    internal string Kind { get; }
    internal long Handle { get; private init; }
    /// <summary>The player's own ped.</summary>
    public static NativeArg LocalPed { get; } = new("local_ped");
    /// <summary>No entity.</summary>
    public static NativeArg Null { get; } = new("null");
    /// <summary>An output parameter; the value comes in NativeResult.Outs.</summary>
    public static NativeArg Out { get; } = new("out");
    public static NativeArg Entity(GameEntity entity) => new("entity") { Handle = entity.Handle };

    /// <summary>The wire form, or null when the value does not fit the type.</summary>
    internal static object? Encode(char type, object? a)
    {
        if ("PVOE".Contains(type))
            return a switch
            {
                NativeArg { Kind: "out" } => null,
                NativeArg n when n.Kind != "local_ped" || type is 'P' or 'E' => new { t = n.Kind, v = n.Handle },
                Npc npc when type is 'P' or 'E' => new { t = "entity", v = npc.Handle },
                Vehicle car when type is 'V' or 'E' => new { t = "entity", v = car.Handle },
                NativeRef { IsNull: true } => new { t = "null", v = 0L },
                NativeRef r => new { t = "ref", v = r.Id },
                _ => null
            };
        if ("IHBFW".Contains(type)) return a is NativeArg { Kind: "out" } ? new { t = "out", v = 0L } : null;
        if (type == 'v')
            return a is Vector3 p && float.IsFinite(p.X + p.Y + p.Z) ? new { t = "vec3", v = new[] { p.X, p.Y, p.Z } } : null;
        if (type == 'f')
            return a switch
            {
                float f when float.IsFinite(f) => new { t = "float", v = f },
                int i => new { t = "float", v = (float)i },
                double d when double.IsFinite(d) && Math.Abs(d) < 3e38 => new { t = "float", v = (float)d },
                _ => null
            };
        if (type == 'b') return a switch { bool b => new { t = "int", v = b ? 1L : 0L }, int i and (0 or 1) => new { t = "int", v = (long)i }, _ => null };
        return a switch
        {
            int i => new { t = "int", v = (long)i },
            uint u => new { t = "int", v = (long)u },
            // 64 bits do not survive JSON numbers.
            long l when type == 'q' => new { t = "long", v = $"0x{unchecked((ulong)l):x16}" },
            ulong u when type == 'q' => new { t = "long", v = $"0x{u:x16}" },
            _ => null
        };
    }
}
