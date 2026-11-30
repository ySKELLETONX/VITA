using System.Reflection;
using System.Text;
using System.Text.Encodings.Web;
using System.Text.Json;
using System.Text.RegularExpressions;

namespace Vita.Scripting;

internal static class Program
{
    private const int MaxBytes = 4096;
    private const long MaxSafeInteger = (1L << 53) - 1;
    private static readonly JsonSerializerOptions ProtocolJson = new()
    {
        Encoder = JavaScriptEncoder.UnsafeRelaxedJsonEscaping
    };

    private static async Task<int> Main(string[] args)
    {
        // The protocol is UTF-8 with LF on every system; Console.Out follows the system's.
        var protocolOutput = new StreamWriter(Console.OpenStandardOutput(), new UTF8Encoding(false)) { NewLine = "\n", AutoFlush = true };
        try
        {
            if (args.Length != 1) throw new InvalidDataException("expected gamemode assembly path");
            using var protocolInput = new StreamReader(Console.OpenStandardInput(), new UTF8Encoding(false, true));
            var raw = ReadProtocolLine(protocolInput, MaxBytes);
            if (raw is null)
                throw new InvalidDataException("invalid input line");
            using var document = JsonDocument.Parse(raw);
            var root = document.RootElement;
            var version = root.GetProperty("bridge_version").GetInt32();
            if (version is not (1 or 2)) throw new InvalidDataException("bridge version mismatch");
            if (version == 1 && protocolInput.ReadToEnd().Length != 0)
                throw new InvalidDataException("expected one JSON line");
            var e = root.GetProperty("event");
            bool admission = e.ValueKind == JsonValueKind.String && e.GetString() == "pre_join";
            var gameEvent = admission ? new Event("pre_join", root.GetProperty("room").GetString()!, "",
                root.GetProperty("name").GetString()!, root.GetProperty("visible_players").GetInt32(),
                32, "", 0, 0, 0) : new Event(
                e.GetProperty("type").GetString()!, e.GetProperty("room").GetString()!,
                e.GetProperty("player_id").GetString()!, e.GetProperty("player_name").GetString()!,
                e.GetProperty("room_count").GetInt32(), e.GetProperty("room_capacity").GetInt32(),
                e.GetProperty("leave_reason").GetString()!, e.GetProperty("tick").GetInt64(),
                e.GetProperty("respawn_seq").GetInt64(), e.GetProperty("spawn_epoch").GetUInt32());
            Validate(gameEvent);
            var configuration = GamemodeConfiguration.Load();
            // Plugin Console.WriteLine must never become a protocol frame.
            Console.SetOut(Console.Error);
            var assembly = Assembly.LoadFrom(Path.GetFullPath(args[0]));
            var implementation = assembly.GetTypes().Single(t =>
                (typeof(IGamemode).IsAssignableFrom(t) || typeof(IAsyncGamemode).IsAssignableFrom(t)) &&
                t is { IsClass: true, IsAbstract: false });
            var mode = Activator.CreateInstance(implementation)!;
            ModeResult result;
            if (mode is IAsyncGamemode asyncMode)
            {
                using var timeout = new CancellationTokenSource(configuration.CallbackTimeoutMs);
                var typed = gameEvent.Type switch
                {
                    "pre_join" => (GamemodeEvent)new PreJoinEvent(gameEvent),
                    "player_joined" => new PlayerJoinedEvent(gameEvent),
                    "player_left" => new PlayerLeftEvent(gameEvent),
                    "respawn" => new RespawnEvent(gameEvent),
                    _ => throw new InvalidDataException("invalid event")
                };
                var storage = new RoomStorage(protocolInput, protocolOutput, timeout.Token, version == 2);
                result = await asyncMode.OnEventAsync(typed, new GamemodeContext(timeout.Token, configuration, storage))
                    .AsTask().WaitAsync(timeout.Token);
            }
            else result = ((IGamemode)mode).OnEvent(gameEvent);
            if (result is null) throw new InvalidDataException("null result");
            var logs = result.Logs ?? Array.Empty<string>();
            var messages = result.Messages ?? Array.Empty<PlayerMessage>();
            if (result.RejectCode.Length > 0 && (gameEvent.Type != "pre_join" ||
                !Regex.IsMatch(result.RejectCode, "^[a-z][a-z0-9_]{0,31}$"))) throw new InvalidDataException("invalid reject_code");
            if (logs.Length > 8 || logs.Any(s => s is null || Encoding.UTF8.GetByteCount(s) > 256 || s.IndexOfAny(['\r', '\n', '\0']) >= 0))
                throw new InvalidDataException("invalid logs");
            if (messages.Length > 8 || (admission && messages.Length > 0) ||
                messages.Any(m => m is null || !Guid.TryParseExact(m.PlayerId, "D", out _) ||
                    string.IsNullOrEmpty(m.Text) || new UTF8Encoding(false, true).GetByteCount(m.Text) > 256 ||
                    m.Text.Any(char.IsControl)))
                throw new InvalidDataException("invalid messages");
            var line = admission
                ? JsonSerializer.Serialize(new { bridge_version = version, allow = result.RejectCode.Length == 0, reason = result.RejectCode }, ProtocolJson)
                : JsonSerializer.Serialize(new { bridge_version = version, decision = result.RejectCode.Length > 0 ? "reject" : "allow", reject_code = result.RejectCode, logs,
                    messages = messages.Select(m => new { player_id = m.PlayerId, text = m.Text }) }, ProtocolJson);
            if (Encoding.UTF8.GetByteCount(line) + 1 > MaxBytes)
                throw new InvalidDataException("output too large");
            protocolOutput.WriteLine(line);
            return 0;
        }
        catch (Exception ex)
        {
            Console.Error.WriteLine($"gamemode bridge: {ex.Message}");
            return 1;
        }
    }

    internal static string? ReadProtocolLine(TextReader input, int maxBytes)
    {
        var line = new StringBuilder();
        for (int ch; (ch = input.Read()) >= 0;)
        {
            if (ch == '\n')
            {
                if (line.Length > 0 && line[^1] == '\r') line.Length--;
                var text = line.ToString();
                if (text.Contains('\r')) throw new InvalidDataException("invalid input frame");
                return text;
            }
            if (line.Length >= maxBytes - 1)
                throw new InvalidDataException("invalid input frame");
            line.Append((char)ch);
        }
        if (line.Length != 0) throw new InvalidDataException("unterminated input frame");
        return null;
    }

    private static void Validate(Event e)
    {
        if (e.Type is not ("pre_join" or "player_joined" or "player_left" or "respawn") ||
            !Regex.IsMatch(e.Room, "^[A-Za-z0-9_-]{1,32}$") ||
            string.IsNullOrWhiteSpace(e.PlayerName) || e.PlayerName.EnumerateRunes().Count() > 24 ||
            e.PlayerName.Any(char.IsControl) || e.RoomCount is < 0 or > 256 ||
            e.RoomCapacity is < 1 or > 256 ||
            (e.Type != "pre_join" && !Guid.TryParseExact(e.PlayerId, "D", out _)) ||
            (e.Type == "player_left" && e.LeaveReason is not ("quit" or "timeout" or "connection_lost" or "protocol_error" or "shutdown")) ||
            e.Tick is < 0 or > MaxSafeInteger || e.RespawnSeq is < 0 or > MaxSafeInteger ||
            (e.Type == "respawn" && (e.RespawnSeq == 0 || e.SpawnEpoch < 2)))
            throw new InvalidDataException("invalid event");
    }
}
