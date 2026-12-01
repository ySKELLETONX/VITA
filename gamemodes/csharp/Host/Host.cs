using System.Collections.Concurrent;
using System.Reflection;
using System.Text;
using System.Text.Encodings.Web;
using System.Text.Json;
using System.Threading.Channels;

namespace Vita.Server;

/// <summary>Protocol pump. All state is touched only by the script thread; the reader posts frames to it.</summary>
internal sealed class Host : SynchronizationContext
{
    internal static readonly JsonSerializerOptions Json = new(JsonSerializerDefaults.Web)
    {
        Encoder = JavaScriptEncoder.UnsafeRelaxedJsonEscaping
    };
    private const int MaxLine = 65536;
    private readonly BlockingCollection<(SendOrPostCallback, object?)> _work = new();
    private readonly Channel<string> _out = Channel.CreateUnbounded<string>(new() { SingleReader = true });
    private readonly Dictionary<string, Player> _players = new();
    private readonly Dictionary<long, TaskCompletionSource<JsonElement>> _requests = new();
    private readonly GameScript _script;
    private long _nextId;
    private bool _stopping;
    private Task _started = Task.CompletedTask;
    internal string StorageKind { get; private set; } = "memory";

    private Host(GameScript script) { _script = script; script.Server = new ServerApi(this); }

    internal IReadOnlyCollection<Player> PlayerList() => _players.Values.ToArray();
    internal Player? FindPlayer(string id) => _players.GetValueOrDefault(id);

    public override void Post(SendOrPostCallback d, object? state)
    {
        try { _work.Add((d, state)); } catch (InvalidOperationException) { /* stopped */ }
    }
    public override void Send(SendOrPostCallback d, object? state) => throw new NotSupportedException();

    internal void Log(string text)
    {
        var line = string.Concat(text.Select(c => char.IsControl(c) ? ' ' : c));
        Write(new { t = "log", text = line.Length > 1000 ? line[..1000] : line });
    }
    private void Write(object frame)
    {
        var line = JsonSerializer.Serialize(frame, Json);
        if (Encoding.UTF8.GetByteCount(line) >= MaxLine) throw new CommandException("too_large");
        _out.Writer.TryWrite(line);
    }
    internal Task<JsonElement> Request(object frame)
    {
        if (_stopping) return Task.FromException<JsonElement>(new CommandException("host_stopping"));
        var node = JsonSerializer.SerializeToNode(frame, Json)!.AsObject();
        var id = ++_nextId;
        node["id"] = id;
        var done = new TaskCompletionSource<JsonElement>(TaskCreationOptions.RunContinuationsAsynchronously);
        _requests[id] = done;
        try { Write(node); }
        catch (CommandException e) { _requests.Remove(id); done.SetException(e); }
        return done.Task;
    }
    internal IDisposable Timer(TimeSpan period, Func<Task> callback, bool repeat)
    {
        if (period < TimeSpan.FromMilliseconds(10)) throw new ArgumentOutOfRangeException(nameof(period));
        var cancel = new CancellationTokenSource();
        Guard("timer", async () =>
        {
            do
            {
                try { await Task.Delay(period, cancel.Token); } catch (OperationCanceledException) { return; }
                if (_stopping || cancel.IsCancellationRequested) return;
                // A failing callback is logged and does not end a repeating timer.
                try { await callback(); } catch (Exception e) { Log($"timer failed: {e.GetType().Name}: {e.Message}"); }
            } while (repeat);
        });
        return new Canceller(cancel);
    }
    private sealed class Canceller(CancellationTokenSource source) : IDisposable { public void Dispose() => source.Cancel(); }

    private async void Guard(string what, Func<Task> action)
    {
        try { await action(); }
        catch (Exception e) { Log($"{what} failed: {e.GetType().Name}: {e.Message}"); }
    }
    // Events wait for OnStartAsync, so scripts can load their state first.
    private void Event(string what, Func<Task> action) => Guard(what, async () => { await _started; await action(); });

    private static Pose? ReadPose(JsonElement e) => e.ValueKind != JsonValueKind.Object ? null : new Pose(
        e.GetProperty("x").GetDouble(), e.GetProperty("y").GetDouble(), e.GetProperty("z").GetDouble(), e.GetProperty("heading").GetDouble());
    private static HashSet<string> ReadOps(JsonElement e) => e.EnumerateArray().Select(x => x.GetString()!).ToHashSet();

    private void Handle(JsonElement f)
    {
        switch (f.GetProperty("t").GetString())
        {
            case "hello":
                StorageKind = f.GetProperty("storage").GetString()!;
                foreach (var p in f.GetProperty("players").EnumerateArray())
                {
                    var id = p.GetProperty("id").GetString()!;
                    _players[id] = new(this, id, p.GetProperty("name").GetString()!, p.GetProperty("room").GetString()!)
                    { Pose = ReadPose(p.GetProperty("pose")), Operations = ReadOps(p.GetProperty("ops")), Identified = p.GetProperty("identified").GetBoolean() };
                }
                // Screens left by a previous host process have no handlers anymore.
                foreach (var p in _players.Values.Where(p => p.Supports("ui.clear")))
                    Guard("ui.clear", () => p.CommandAsync("ui.clear"));
                _started = Start();
                break;
            case "pre_join":
            {
                var id = f.GetProperty("id").GetInt64();
                var request = new JoinRequest(f.GetProperty("room").GetString()!, f.GetProperty("name").GetString()!,
                    f.GetProperty("visible").GetInt32(), f.GetProperty("capacity").GetInt32());
                Event("OnPreJoin", async () =>
                {
                    var decision = JoinDecision.Deny("script_error"); // fail closed
                    try { decision = await _script.OnPreJoinAsync(request); }
                    finally { Write(new { t = "decision", id, allow = decision.Allow, reason = decision.Reason ?? "" }); }
                });
                break;
            }
            case "player_joined":
            {
                var id = f.GetProperty("player").GetString()!;
                var player = _players[id] = new(this, id, f.GetProperty("name").GetString()!, f.GetProperty("room").GetString()!)
                { Operations = ReadOps(f.GetProperty("ops")), Identified = f.GetProperty("identified").GetBoolean() };
                Event("OnPlayerJoined", () => _script.OnPlayerJoinedAsync(player));
                break;
            }
            case "player_left":
                if (_players.Remove(f.GetProperty("player").GetString()!, out var gone))
                {
                    gone.Connected = false;
                    var reason = f.GetProperty("reason").GetString()!;
                    Event("OnPlayerLeft", () => _script.OnPlayerLeftAsync(gone, reason));
                }
                break;
            case "respawn":
                if (FindPlayer(f.GetProperty("player").GetString()!) is { } spawned)
                {
                    var (sequence, epoch) = (f.GetProperty("respawn_seq").GetInt64(), f.GetProperty("spawn_epoch").GetUInt32());
                    Event("OnRespawn", () => _script.OnRespawnAsync(spawned, sequence, epoch));
                }
                break;
            case "pose_violation":
                if (FindPlayer(f.GetProperty("player").GetString()!) is { } moved)
                {
                    var violation = new PoseViolation(f.GetProperty("distance").GetDouble(), f.GetProperty("allowed").GetDouble(),
                        f.GetProperty("rejected").GetBoolean());
                    Event("OnPoseViolation", () => _script.OnPoseViolationAsync(moved, violation));
                }
                break;
            case "capabilities":
                if (FindPlayer(f.GetProperty("player").GetString()!) is { } capable)
                {
                    capable.Operations = ReadOps(f.GetProperty("ops"));
                    Event("OnCapabilities", () => _script.OnCapabilitiesAsync(capable));
                }
                break;
            case "poses":
                foreach (var p in f.GetProperty("players").EnumerateArray())
                    if (FindPlayer(p.GetProperty("id").GetString()!) is { } known) known.Pose = ReadPose(p.GetProperty("pose"));
                break;
            case "ui_event":
                if (FindPlayer(f.GetProperty("player").GetString()!) is { } user &&
                    Enum.TryParse<UiEventKind>(f.GetProperty("kind").GetString(), true, out var kind) && Enum.IsDefined(kind))
                {
                    var e = new UiEvent(f.GetProperty("screen").GetString()!, f.GetProperty("element").GetString()!, kind,
                        f.GetProperty("value").GetString()!);
                    // Forged, late or repeated events do not match an open screen.
                    if (user.Ui.Native.TryGetValue(e.Screen, out var native))
                    {
                        if (!native.Accepts(e)) break;
                        if (kind == UiEventKind.Close) user.Ui.Native.Remove(e.Screen);
                        Event("UI handler", () => native.Run(user, e));
                        Event("OnUiEvent", () => _script.OnUiEventAsync(user, e));
                        break;
                    }
                    if (!user.Ui.Open.TryGetValue(e.Screen, out var screen) || !screen.Accepts(e)) break;
                    if (kind == UiEventKind.Close) user.Ui.Open.Remove(e.Screen);
                    Event("UI handler", () => screen.Run(user, e));
                    Event("OnUiEvent", () => _script.OnUiEventAsync(user, e));
                }
                break;
            case "player_damage":
                if (FindPlayer(f.GetProperty("player").GetString()!) is { } victim)
                {
                    var (attacker, amount) = (FindPlayer(f.GetProperty("from").GetString()!), f.GetProperty("amount").GetInt32());
                    Event("OnPlayerDamage", () => _script.OnPlayerDamageAsync(victim, attacker, amount));
                }
                break;
            case "entity_event":
            {
                var entity = _script.Server.World(f.GetProperty("room").GetString()!).Entity(f.GetProperty("entity").GetInt64());
                var actor = f.GetProperty("player").GetString();
                var e = new EntityEvent(entity, f.GetProperty("event").GetString()!, string.IsNullOrEmpty(actor) ? null : actor,
                    f.GetProperty("amount").GetInt32());
                Event("OnEntityEvent", () => _script.OnEntityEventAsync(e));
                break;
            }
            case "result":
                if (!_requests.Remove(f.GetProperty("id").GetInt64(), out var waiting)) break;
                if (f.GetProperty("ok").GetBoolean()) waiting.SetResult(f.GetProperty("value").Clone());
                else waiting.SetException(new CommandException(f.GetProperty("error").GetString() is { Length: > 0 } code ? code : "failed"));
                break;
        }
    }
    private async Task Start()
    {
        try { await _script.OnStartAsync(); }
        catch (Exception e) { Log($"OnStart failed: {e.GetType().Name}: {e.Message}"); throw; }
    }
    private async Task Stop()
    {
        try { await _script.OnStopAsync().WaitAsync(TimeSpan.FromSeconds(1)); }
        catch (Exception e) { Console.Error.WriteLine($"OnStop failed: {e.Message}"); }
        _stopping = true;
        foreach (var r in _requests.Values) r.TrySetException(new CommandException("host_stopping"));
        _work.CompleteAdding();
    }

    private int Run(TextReader input, TextWriter output)
    {
        SetSynchronizationContext(this);
        var writer = Task.Run(async () =>
        {
            await foreach (var line in _out.Reader.ReadAllAsync()) { output.Write(line); output.Write('\n'); output.Flush(); }
        });
        var reader = new Thread(() =>
        {
            try
            {
                while (input.ReadLine() is { } line)
                {
                    if (line.Length == 0) continue;
                    Post(_ =>
                    {
                        try { using var d = JsonDocument.Parse(line); Handle(d.RootElement); }
                        catch (Exception e) { Console.Error.WriteLine($"script host frame failed: {e.Message}"); }
                    }, null);
                }
            }
            catch (IOException) { }
            Post(_ => Guard("stop", Stop), null);
        }) { IsBackground = true };
        reader.Start();
        foreach (var (callback, state) in _work.GetConsumingEnumerable()) callback(state);
        _out.Writer.Complete();
        writer.Wait(TimeSpan.FromSeconds(1));
        return 0;
    }

    private static int Main(string[] args)
    {
        try
        {
            if (args.Length != 1) throw new InvalidDataException("expected script assembly path");
            var output = new StreamWriter(Console.OpenStandardOutput(), new UTF8Encoding(false)) { NewLine = "\n" };
            using var input = new StreamReader(Console.OpenStandardInput(), new UTF8Encoding(false));
            Console.SetOut(Console.Error); // script Console.WriteLine must never become a frame
            var assembly = Assembly.LoadFrom(Path.GetFullPath(args[0]));
            var type = assembly.GetTypes().Single(t => typeof(GameScript).IsAssignableFrom(t) && t is { IsClass: true, IsAbstract: false });
            return new Host((GameScript)Activator.CreateInstance(type)!).Run(input, output);
        }
        catch (Exception e)
        {
            Console.Error.WriteLine($"script host: {e.Message}");
            return 1;
        }
    }
}
