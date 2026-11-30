using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;

namespace Vita.Scripting;

// Compatibility API: existing assemblies can keep implementing IGamemode.
public sealed record Event(string Type, string Room, string PlayerId, string PlayerName,
    int RoomCount, int RoomCapacity, string LeaveReason, long Tick, long RespawnSeq, uint SpawnEpoch);
public sealed record PlayerMessage(string PlayerId, string Text);
public sealed record ModeResult(string RejectCode = "", string[]? Logs = null)
{
    public PlayerMessage[]? Messages { get; init; }
}
public interface IGamemode { ModeResult OnEvent(Event gameEvent); }

// Typed API for new gamemodes. Every callback belongs to a new worker process.
public abstract record GamemodeEvent(Event Raw)
{
    public string Room => Raw.Room;
    public string PlayerName => Raw.PlayerName;
}
public sealed record PreJoinEvent(Event Data) : GamemodeEvent(Data)
{
    public int VisiblePlayers => Raw.RoomCount;
    public int RoomCapacity => Raw.RoomCapacity;
}
public sealed record PlayerJoinedEvent(Event Data) : GamemodeEvent(Data)
{
    public string PlayerId => Raw.PlayerId;
    public long Tick => Raw.Tick;
}
public sealed record PlayerLeftEvent(Event Data) : GamemodeEvent(Data)
{
    public string PlayerId => Raw.PlayerId;
    public string Reason => Raw.LeaveReason;
    public long Tick => Raw.Tick;
}
public sealed record RespawnEvent(Event Data) : GamemodeEvent(Data)
{
    public string PlayerId => Raw.PlayerId;
    public long Tick => Raw.Tick;
    public long Sequence => Raw.RespawnSeq;
    public uint SpawnEpoch => Raw.SpawnEpoch;
}

public interface IAsyncGamemode
{
    ValueTask<ModeResult> OnEventAsync(GamemodeEvent gameEvent, GamemodeContext context);
}

public sealed class GamemodeConfiguration
{
    private static readonly Regex KeyPattern = new("^[A-Z][A-Z0-9_]{0,63}$", RegexOptions.CultureInvariant);
    public int CallbackTimeoutMs { get; }

    private GamemodeConfiguration(int callbackTimeoutMs) => CallbackTimeoutMs = callbackTimeoutMs;
    public static GamemodeConfiguration Load() => new(ReadInt("VITA_CSHARP_CALLBACK_TIMEOUT_MS", 1500, 100, 1800));

    public static int ReadInt(string key, int fallback, int minimum, int maximum)
    {
        ValidateKey(key);
        var raw = Environment.GetEnvironmentVariable(key);
        if (raw is null) return fallback;
        if (!int.TryParse(raw, out var value) || value < minimum || value > maximum)
            throw new InvalidDataException($"invalid configuration: {key}");
        return value;
    }

    public static string ReadChoice(string key, string fallback, params string[] allowed)
    {
        ValidateKey(key);
        var value = Environment.GetEnvironmentVariable(key) ?? fallback;
        if (!allowed.Contains(value, StringComparer.Ordinal))
            throw new InvalidDataException($"invalid configuration: {key}");
        return value;
    }

    private static void ValidateKey(string key)
    {
        if (!KeyPattern.IsMatch(key)) throw new ArgumentException("invalid configuration key", nameof(key));
    }
}

public sealed class GamemodeContext
{
    public CancellationToken CancellationToken { get; }
    public GamemodeConfiguration Configuration { get; }
    public RoomStorage Storage { get; }

    internal GamemodeContext(CancellationToken cancellationToken, GamemodeConfiguration configuration, RoomStorage storage)
    {
        CancellationToken = cancellationToken;
        Configuration = configuration;
        Storage = storage;
    }

    // Timers are scoped to this one callback; they cannot persist across workers.
    public Task DelayAsync(TimeSpan delay) => Task.Delay(delay, CancellationToken);

    public void Log(string level, string message, IReadOnlyDictionary<string, string>? fields = null)
    {
        if (level is not ("info" or "warn" or "error") ||
            string.IsNullOrWhiteSpace(message) || Encoding.UTF8.GetByteCount(message) > 256 ||
            message.IndexOfAny(['\r', '\n', '\0']) >= 0 ||
            fields is { Count: > 8 } ||
            (fields?.Any(pair => pair.Key.Length > 32 ||
                !Regex.IsMatch(pair.Key, "^[a-z][a-z0-9_]*$", RegexOptions.CultureInvariant) ||
                Encoding.UTF8.GetByteCount(pair.Value) > 128 || pair.Value.IndexOfAny(['\r', '\n', '\0']) >= 0) ?? false))
            throw new InvalidDataException("invalid structured log");
        Console.Error.WriteLine(JsonSerializer.Serialize(new { kind = "gamemode_log", level, message, fields }));
    }
}

public sealed record StoredValue<T>(T? Value, long Revision);

// The server selects the room and gamemode namespace for each callback.
public sealed class RoomStorage
{
    private readonly TextReader _input;
    private readonly TextWriter _output;
    private readonly CancellationToken _cancellation;
    private readonly bool _enabled;
    private readonly object _sync = new();
    internal RoomStorage(TextReader input, TextWriter output, CancellationToken cancellation, bool enabled)
        => (_input, _output, _cancellation, _enabled) = (input, output, cancellation, enabled);

    public ValueTask<StoredValue<T>?> GetAsync<T>(string key)
    {
        using var reply = Call("storage_get", key, null, null);
        var root = reply.RootElement;
        return ValueTask.FromResult(root.GetProperty("found").GetBoolean()
            ? new StoredValue<T>(root.GetProperty("value").Deserialize<T>(), root.GetProperty("revision").GetInt64())
            : null);
    }

    // Revision 0 creates only. A null return is a conflict; reread before retrying.
    public ValueTask<long?> PutAsync<T>(string key, T value, long expectedRevision)
    {
        if (expectedRevision < 0 || expectedRevision >= (1L << 53) - 1)
            throw new ArgumentOutOfRangeException(nameof(expectedRevision));
        using var reply = Call("storage_put", key, JsonSerializer.SerializeToElement(value), expectedRevision);
        var root = reply.RootElement;
        return ValueTask.FromResult(root.GetProperty("found").GetBoolean()
            ? (long?)root.GetProperty("revision").GetInt64() : null);
    }

    private JsonDocument Call(string kind, string key, JsonElement? value, long? expectedRevision)
    {
        if (!_enabled) throw new InvalidOperationException("room storage requires bridge version 2");
        if (key is null || !Regex.IsMatch(key, "^[A-Za-z0-9_.:-]{1,64}$", RegexOptions.CultureInvariant))
            throw new ArgumentException("invalid storage key", nameof(key));
        _cancellation.ThrowIfCancellationRequested();
        lock (_sync)
        {
            var line = kind == "storage_get"
                ? JsonSerializer.Serialize(new { bridge_version = 2, kind, key })
                : JsonSerializer.Serialize(new { bridge_version = 2, kind, key, value, expected_revision = expectedRevision });
            if (Encoding.UTF8.GetByteCount(line) + 1 > 20000) throw new InvalidDataException("storage request too large");
            _output.WriteLine(line);
            _output.Flush();
            var response = Program.ReadProtocolLine(_input, 20000);
            if (response is null || Encoding.UTF8.GetByteCount(response) + 1 > 20000)
                throw new InvalidDataException("invalid storage response");
            var document = JsonDocument.Parse(response);
            var root = document.RootElement;
            if (root.GetProperty("bridge_version").GetInt32() != 2 ||
                root.GetProperty("kind").GetString() != "storage_result")
            {
                document.Dispose();
                throw new InvalidDataException("storage operation failed");
            }
            _ = root.GetProperty("found").GetBoolean();
            _ = root.GetProperty("revision").GetInt64();
            _ = root.GetProperty("value");
            _cancellation.ThrowIfCancellationRequested();
            return document;
        }
    }
}
