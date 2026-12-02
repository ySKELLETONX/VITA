#include <utility>
#include <boost/asio.hpp>
#include <boost/asio/signal_set.hpp>
#include <boost/beast.hpp>
#include <boost/uuid/random_generator.hpp>
#include <boost/uuid/uuid_io.hpp>
#include <nlohmann/json.hpp>
#include "world.hpp"
#include "storage.hpp"
#include "script_host.hpp"
#include "announcer.hpp"
#include "platform.hpp"
#include "limits.hpp"
#include "sha256.hpp"
#include "start_save.hpp"
#include "../scripting/bridge.hpp"

#include <algorithm>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <csignal>
#include <cstdlib>
#include <deque>
#include <fstream>
#include <iostream>
#include <map>
#include <memory>
#include <mutex>
#include <optional>
#include <set>
#include <string>
#include <thread>
#include <vector>

namespace asio = boost::asio;
namespace beast = boost::beast;
namespace http = beast::http;
namespace ws = beast::websocket;
using tcp = asio::ip::tcp;
using json = nlohmann::json;
using Clock = std::chrono::steady_clock;
using namespace std::chrono_literals;

namespace {
constexpr std::uint64_t max_seq = (1ULL << 53) - 1;
constexpr std::size_t max_players = 256, room_capacity = 32, max_connections = 288;
constexpr int tick_hz = 20;
using vita::World;
using vita::Storage;
using vita::Player;

// Committed world events are notifications for the gamemode: each one starts a
// worker process, so in-flight dispatches are bounded and the excess is dropped
// (and logged) instead of letting rapid respawns multiply processes.
struct ScriptEvents final : vita::EventSink {
    static constexpr int max_in_flight = 2;
    asio::thread_pool& workers;
    asio::io_context& io;
    World& world;
    std::shared_ptr<vita::scripting::Bridge> bridge;
    std::shared_ptr<std::atomic<int>> in_flight = std::make_shared<std::atomic<int>>(0);
    std::uint64_t dropped = 0;
    ScriptEvents(asio::thread_pool& pool, asio::io_context& context, World& state,
                 std::shared_ptr<vita::scripting::Bridge> b)
        : workers(pool), io(context), world(state), bridge(std::move(b)) {}
    void on_world_event(const vita::WorldEvent& e) override {
        if (in_flight->load() >= max_in_flight) {
            if (++dropped % 100 == 1) std::cerr << "gamemode busy: " << dropped << " event notification(s) dropped\n";
            return;
        }
        ++*in_flight;
        vita::scripting::Event event;
        event.type = e.kind == vita::WorldEvent::Kind::joined ? vita::scripting::Event::Type::player_joined :
            e.kind == vita::WorldEvent::Kind::left ? vita::scripting::Event::Type::player_left : vita::scripting::Event::Type::respawn;
        event.room=e.room; event.player_id=e.player_id; event.player_name=e.name;
        event.leave_reason=e.reason; event.tick=e.tick; event.respawn_seq=e.respawn_seq; event.spawn_epoch=e.spawn_epoch;
        asio::post(workers, [bridge=bridge, in_flight=in_flight, &io=io, &world=world, event=std::move(event)] {
            auto result=bridge->dispatch(event);
            --*in_flight;
            // One write per line: concurrent workers must not interleave output.
            if(!result.ok()) { std::string line = "gamemode event failed: " + result.error + "\n"; std::cerr << line; }
            for(const auto& log:result.logs) { std::string line = "gamemode: " + log + "\n"; std::cerr << line; }
            if (result.ok() && !result.messages.empty())
                asio::post(io, [&world, room=event.room, messages=std::move(result.messages)] {
                    for (const auto& message : messages) world.gamemode_message(room, message.player_id, message.text);
                });
        });
    }
};

struct App;
struct Session : std::enable_shared_from_this<Session> {
    ws::stream<beast::tcp_stream> socket;
    beast::flat_buffer buffer;
    asio::steady_timer timer;
    std::shared_ptr<App> app;
    std::shared_ptr<void> slot;
    std::deque<std::string> writes;
    std::string id, room, name, ip, identity;
    Clock::time_point reserved_at = Clock::now(), last_command = Clock::now(), rate_window = Clock::now();
    int received = 0;
    int version = 4;  // negotiated in join: 5 engine poses, 6 gamemode messages, 7 game commands, 8 shared world
    bool ready = false, closing = false, writing = false, finalized = false, admitting = false;
    bool insert_pending = false;
    std::optional<Player> pending_cleanup;
    std::string reason = "connection_lost";
    Session(beast::tcp_stream&& stream, std::shared_ptr<App> app_, std::shared_ptr<void> slot_);
    void start(http::request<http::string_body> request);
    void read();
    void on_message();
    void identify(std::string name);
    void admit(std::string name);
    void reserve_join(std::string name);
    void pulse();
    void queue(json message);
    void write();
    void fail(const std::string& code, const std::string& why = "protocol_error");
    void finish();
    void shutdown();
    void replaced() { if (!closing) { fail("replaced", "quit"); } }
};

struct App : std::enable_shared_from_this<App> {
    asio::io_context& io;
    tcp::acceptor acceptor;
    asio::steady_timer tick_timer;
    asio::signal_set signals;
    World world;
    Storage storage;
    asio::thread_pool workers{4};   // storage and admission
    asio::thread_pool scripts{2};   // gamemode event notifications only
    std::shared_ptr<vita::scripting::Bridge> admission;
    std::shared_ptr<vita::ScriptHost> host;  // VITA_GAMEMODE=csharp-host
    std::string token;
    std::string admin_token;            // VITA_ADMIN_TOKEN: empty turns /v1/admin off
    enum class Accounts { off, optional, required } accounts = Accounts::off;
    std::map<std::string, std::string> room_tokens;  // VITA_ROOMS_FILE: rooms with a token of their own
    vita::OriginLimits limits;
    vita::Metrics metrics;
    bool trust_proxy = false;           // VITA_TRUST_PROXY=1: address from X-Forwarded-For of a local proxy
    std::filesystem::path backup_dir;
    asio::steady_timer backup_timer{io};
    std::chrono::minutes backup_every{0};
    std::size_t backup_keep = 7;
    bool open = false;                  // VITA_PUBLIC=1: an empty token is accepted in the lobby
    bool story_complete = false;        // VITA_STORY_COMPLETE=1: clients play with the story finished, no missions
    std::string start_save, start_save_sha256;  // VITA_START_SAVE: packed saves every player starts from
    std::string server_name = "VITA", server_description, lobby = "amigos";
    std::shared_ptr<vita::Announcer> announcer;  // VITA_DIRECTORY_URL
    std::chrono::milliseconds ready_timeout{300000};
    std::atomic<std::size_t> connections{0};
    std::mutex sessions_mutex;
    std::vector<std::weak_ptr<Session>> sessions;
    bool stopping = false;
    App(asio::io_context& context, tcp::endpoint endpoint, std::string token_, std::string database)
        : io(context), acceptor(context), tick_timer(context), signals(context), storage(std::move(database)), token(std::move(token_)) {
        acceptor.open(endpoint.protocol());
#ifdef _WIN32
        // SO_REUSEADDR on Windows would let another program take the port over.
        using exclusive = asio::detail::socket_option::boolean<SOL_SOCKET, SO_EXCLUSIVEADDRUSE>;
        acceptor.set_option(exclusive(true));
#else
        acceptor.set_option(asio::socket_base::reuse_address(true));
#endif
        acceptor.bind(endpoint);
        acceptor.listen();
    }
    void accept();
    void tick() {
        tick_timer.expires_after(50ms);
        auto self = shared_from_this();
        tick_timer.async_wait([self](beast::error_code ec) {
            if (ec || self->stopping) return;
            const auto began = Clock::now();
            self->world.step();
            self->metrics.tick(Clock::now() - began);
            self->tick();
        });
    }
    json status() {
        auto [players, rooms] = world.counts();
        return {{"project", "VITA"}, {"protocol", 4}, {"protocols", {4, 5, 6, 7, 8}}, {"tick_hz", 20}, {"players", players}, {"rooms", rooms},
            {"server", {{"name", server_name}, {"description", server_description}, {"open", open}, {"accounts", accounts == Accounts::off ? "off" : accounts == Accounts::optional ? "optional" : "required"},
                {"lobby", lobby}, {"lobby_players", world.visible_in_room(lobby)}, {"max_players", room_capacity},
                {"story", story_complete ? "completed" : "game"},
                {"start_save", start_save.empty() ? json(nullptr) : json{{"sha256", start_save_sha256}, {"bytes", start_save.size()}}}}},
            {"storage", storage.kind()}, {"game_adapter", "not_implemented"},
            {"network", {{"rooms", true}, {"per_connection_ids", true}, {"join_leave_events", true},
                {"ready_handshake", true}, {"ready_timeout_ms", ready_timeout.count()}, {"respawn", "server_authoritative_simulation"},
                {"position_authority", "server_simulation_2d"}, {"session_resume", false},
                {"engine_pose_relay", "v5_client_reported"}, {"gamemode_messages", "v6_targeted"}, {"game_commands", "v7_client_executed"}, {"vehicle_appearance", "v7_client_reported"},
                {"shared_world", "v8"}, {"stream_radius", world.stream_radius()},
                {"pose_policy", world.pose_policy() == vita::PosePolicy::off ? "off" :
                    world.pose_policy() == vita::PosePolicy::report ? "report" : "enforce"}}},
            {"script_host", host ? (host->running() ? "running" : "down") : "none"},
            {"game", {{"adapter", "not_implemented"}, {"entity_sync", false}, {"engine_respawn", false},
                {"engine_observed_ready", false}, {"airport_engine_coordinates_verified", false},
                {"airport_engine_point_configured", world.engine_airport().has_value()}}}};
    }
    // Ends another session of the same account, whatever its state.
    void replace(const std::string& player) {
        std::lock_guard lock(sessions_mutex);
        for (auto& weak : sessions)
            if (auto session = weak.lock(); session && session->id == player) asio::post(io, [session] { session->replaced(); });
        // Out of the world now, so that the new session is not refused as a duplicate.
        world.kick(player);
    }
    json players_json();
    std::string admin(const http::request<http::string_body>& request, json& out);
    std::string metrics_text();
    void schedule_backup();
    std::string backup_now(std::string& name);
    void stop() {
        if (stopping) return;
        stopping = true;
        signals.cancel();  // a pending wait would keep io.run alive
        beast::error_code ec;
        acceptor.close(ec);
        tick_timer.cancel();
        backup_timer.cancel();
        if (announcer) announcer->stop();
        if (host) host->stop();
        std::lock_guard lock(sessions_mutex);
        for (auto& weak : sessions) if (auto session = weak.lock()) asio::post(io, [session] { session->shutdown(); });
    }
};

bool exact(const json& j, std::initializer_list<const char*> fields) {
    if (!j.is_object() || j.size() != fields.size()) return false;
    for (const char* field : fields) if (!j.contains(field)) return false;
    return true;
}
bool vehicle_pose(const json& j, vita::EnginePose& pose) {
    auto vec = [](const json& v, double& x, double& y, double& z) {
        if (!exact(v, {"x", "y", "z"}) || !v["x"].is_number() || !v["y"].is_number() || !v["z"].is_number()) return false;
        x = v["x"].get<double>(); y = v["y"].get<double>(); z = v["z"].get<double>();
        return true;
    };
    vita::VehiclePose v;
    const bool spec = j.is_object() && j.contains("spec");
    if (!(spec ? exact(j, {"model", "seat", "driver", "position", "forward", "up", "spec"})
               : exact(j, {"model", "seat", "driver", "position", "forward", "up"})) || !j["model"].is_string() ||
        !j["seat"].is_number_integer() || !(j["driver"].is_null() || j["driver"].is_string()) ||
        !vec(j["position"], v.x, v.y, v.z) || !vec(j["forward"], v.fx, v.fy, v.fz) || !vec(j["up"], v.ux, v.uy, v.uz)) return false;
    if (spec) {
        if (!j["spec"].is_array() || j["spec"].size() != vita::vehicle_spec_size) return false;
        for (const auto& h : j["spec"]) {
            if (!h.is_number_integer() || h < 0 || h > 0xffffffffLL) return false;
            v.spec.push_back(h.get<std::uint32_t>());
        }
    }
    v.model = j["model"].get<std::string>();
    const auto seat = j["seat"].get<std::int64_t>();
    v.seat = seat < 0 || seat > 15 ? -1 : static_cast<int>(seat);  // range reported as invalid_pose
    if (j["driver"].is_string()) v.driver = j["driver"].get<std::string>();
    pose.vehicle = std::move(v);
    return true;
}
bool sequence(const json& value, std::uint64_t& out) {
    if (!value.is_number_unsigned() && !value.is_number_integer()) return false;
    if (value.is_number_integer() && value.get<std::int64_t>() < 0) return false;
    out = value.get<std::uint64_t>();
    return true;
}

Session::Session(beast::tcp_stream&& stream, std::shared_ptr<App> app_, std::shared_ptr<void> slot_)
    : socket(std::move(stream)), timer(socket.get_executor()), app(std::move(app_)), slot(std::move(slot_)) {}
void Session::start(http::request<http::string_body> request) {
    socket.read_message_max(4096);
    // The 5 s HTTP read deadline set on the tcp_stream survives the upgrade and
    // would kill every session; websocket timeouts take over from here.
    beast::get_lowest_layer(socket).expires_never();
    socket.set_option(ws::stream_base::timeout::suggested(beast::role_type::server));
    auto self = shared_from_this();
    socket.async_accept(request, [self](beast::error_code ec) { if (!ec) { self->read(); self->pulse(); } });
}
void Session::read() {
    auto self = shared_from_this();
    socket.async_read(buffer, [self](beast::error_code ec, std::size_t) {
        if (ec) {
            if (ec != ws::error::closed && !self->closing) std::cerr << "read ended: " << self->id << ": " << ec.message() << '\n';
            if (!self->closing) self->reason = ec == ws::error::closed ? "quit" : "connection_lost";
            self->finish(); return;
        }
        self->on_message();
        self->buffer.consume(self->buffer.size());
        if (!self->closing && !self->admitting) self->read();
    });
}
void Session::on_message() {
    if (closing) return;
    if (!socket.got_text()) { fail(id.empty() ? "join_required" : "invalid_message"); return; }
    std::string raw = beast::buffers_to_string(buffer.data());
    ++app->metrics.messages_in;
    app->metrics.bytes_in += raw.size();
    json msg = json::parse(raw, nullptr, false);
    if (id.empty()) {
        json join = msg;
        // v8: a secret only this player's launcher knows; it owns the nickname.
        if (msg.is_object() && msg.value("version", json()) == 8 && msg.contains("identity")) {
            const auto& secret = msg["identity"];
            if (!secret.is_string() || secret.get<std::string>().size() != 64 ||
                secret.get<std::string>().find_first_not_of("0123456789abcdef") != std::string::npos) { fail("invalid_join"); return; }
            identity = secret.get<std::string>();
            join.erase("identity");
        }
        if (!exact(join, {"type", "version", "token", "room", "name"}) || !msg["type"].is_string() || msg["type"] != "join" ||
            !msg["version"].is_number_integer() || !msg["token"].is_string() || !msg["room"].is_string() || !msg["name"].is_string()) { fail("invalid_join"); return; }
        if (msg["version"] != 4 && msg["version"] != 5 && msg["version"] != 6 && msg["version"] != 7 && msg["version"] != 8) { fail("protocol_mismatch"); return; }
        version = msg["version"].get<int>();
        // An open server takes players without a token, only in its lobby; every
        // other room (and a wrong token) still needs the operator's token.
        const auto given = msg["token"].get<std::string>();
        const bool guest = app->open && given.empty() && msg["room"].get<std::string>() == app->lobby;
        room = msg["room"].get<std::string>();
        auto own = app->room_tokens.find(room);
        const bool room_member = own != app->room_tokens.end() && vita::same_secret(given, own->second);
        if (!guest && !room_member && !vita::same_secret(given, app->token)) {
            app->limits.failed(ip, Clock::now());
            fail("unauthorized"); return;
        }
        name = msg["name"].get<std::string>();
        if (!vita::valid_room(room) || !vita::valid_name(name)) { fail("invalid_identity"); return; }
        identify(name);
        return;
    }
    if (Clock::now() - rate_window >= 1s) { rate_window = Clock::now(); received = 0; }
    if (++received > 80) { fail("rate_limited"); return; }
    if (!msg.is_object() || !msg.value("type", json()).is_string()) { fail("invalid_message"); return; }
    auto type = msg["type"].get<std::string>();
    if (type == "ready" && exact(msg, {"type"})) {
        if (ready) { fail("already_ready"); return; }
        auto code = app->world.activate(id);
        if (!code.empty()) { fail(code, "connection_lost"); return; }
        ready = true; last_command = Clock::now();
        return;
    }
    if (type == "capabilities" && version >= 7) {
        // Operations this client's game adapter says it can run; sent any time.
        if (!exact(msg, {"type", "ops"}) || !msg["ops"].is_array() || msg["ops"].size() > 64) { fail("invalid_message"); return; }
        std::set<std::string> ops;
        for (const auto& op : msg["ops"]) {
            if (!op.is_string()) { fail("invalid_message"); return; }
            auto text = op.get<std::string>();
            if (text.empty() || text.size() > 32 || text.find_first_not_of("abcdefghijklmnopqrstuvwxyz_.") != std::string::npos) { fail("invalid_message"); return; }
            ops.insert(std::move(text));
        }
        if (version >= 8) app->world.set_can_own(id, ops.count("entity.sync") != 0);
        if (app->host) app->host->set_capabilities(id, std::move(ops));
        return;
    }
    if (type == "ui_event" && version >= 7) {
        if (!exact(msg, {"type", "screen", "element", "kind", "value"})) { fail("invalid_message"); return; }
        for (const char* field : {"screen", "element", "kind", "value"})
            if (!msg[field].is_string()) { fail("invalid_message"); return; }
        const auto screen = msg["screen"].get<std::string>(), element = msg["element"].get<std::string>();
        const auto kind = msg["kind"].get<std::string>(), value = msg["value"].get<std::string>();
        const char* ids = "abcdefghijklmnopqrstuvwxyz0123456789_-";
        if (screen.empty() || screen.size() > 32 || screen.find_first_not_of(ids) != std::string::npos ||
            element.size() > 32 || element.find_first_not_of(ids) != std::string::npos ||
            kind.size() > 16 || value.size() > 512) { fail("invalid_message"); return; }
        if (!ready) { fail("not_ready"); return; }
        if (app->host) app->host->ui_event(id, screen, element, kind, value);
        return;
    }
    if (type == "game_result" && version >= 7) {
        std::uint64_t command = 0;
        if (!exact(msg, {"type", "id", "ok", "error", "value"}) || !sequence(msg["id"], command) ||
            !msg["ok"].is_boolean() || !msg["error"].is_string() || msg["error"].get<std::string>().size() > 64) { fail("invalid_message"); return; }
        if (!ready) { fail("not_ready"); return; }
        if (app->host) app->host->game_result(id, command, msg["ok"].get<bool>(), msg["error"].get<std::string>(), msg["value"]);
        return;
    }
    if (version >= 8 && type == "player_damage") {
        if (!ready) { fail("not_ready"); return; }
        if (!exact(msg, {"type", "id", "amount"}) || !msg["id"].is_string() || !msg["amount"].is_number_integer() ||
            msg["amount"] < 1 || msg["amount"] > 10000) { fail("invalid_message"); return; }
        auto code = app->world.player_damage(id, msg["id"].get<std::string>(), msg["amount"].get<int>());
        if (!code.empty()) { fail(code, code == "unknown_player" ? "connection_lost" : "protocol_error"); return; }
        last_command = Clock::now();
        return;
    }
    if (version >= 8 && (type == "entity_state" || type == "entity_damage" || type == "ambient")) {
        if (!ready) { fail("not_ready"); return; }
        std::string code = "invalid_message";
        if (type == "entity_state") {
            if (exact(msg, {"type", "states"})) code = app->world.entity_state(id, msg["states"]);
        } else if (type == "ambient") {
            if (exact(msg, {"type", "add", "remove"})) code = app->world.ambient(id, msg);
        } else {
            std::uint64_t entity = 0;
            if (exact(msg, {"type", "id", "amount"}) && sequence(msg["id"], entity) && msg["amount"].is_number_integer() &&
                msg["amount"] >= 1 && msg["amount"] <= 10000)
                code = app->world.entity_damage(id, entity, msg["amount"].get<int>());
        }
        if (!code.empty()) { fail(code, code == "unknown_player" ? "connection_lost" : "protocol_error"); return; }
        last_command = Clock::now();
        return;
    }
    // A malformed command is invalid_message even before ready; a well-formed
    // one before ready is not_ready.
    std::uint64_t seq = 0;
    bool respawn = type == "respawn";
    double x = 0, y = 0;
    if (type == "pose" && version >= 5) {
        // v5: engine pose observed by this player's own bridge. Never a
        // respawn destination; the server keeps choosing that.
        vita::EnginePose pose;
        const bool in_vehicle = version >= 7 && msg.contains("vehicle");
        const bool armed = version >= 8 && msg.contains("weapon");
        json plain = msg;
        if (in_vehicle) plain.erase("vehicle");
        if (armed) plain.erase("weapon");
        const bool firing = version >= 8 && msg.contains("fire");
        if (firing) plain.erase("fire");
        if (!exact(plain, {"type", "seq", "position", "heading"}) || !sequence(msg["seq"], seq) || (armed && !msg["weapon"].is_string()) ||
            !exact(msg["position"], {"x", "y", "z"}) || !msg["position"]["x"].is_number() ||
            !msg["position"]["y"].is_number() || !msg["position"]["z"].is_number() || !msg["heading"].is_number()) {
            fail("invalid_message"); return;
        }
        pose.x = msg["position"]["x"].get<double>(); pose.y = msg["position"]["y"].get<double>();
        pose.z = msg["position"]["z"].get<double>(); pose.heading = msg["heading"].get<double>();
        if (in_vehicle && !vehicle_pose(msg["vehicle"], pose)) { fail("invalid_message"); return; }
        if (firing) {
            const auto& f = msg["fire"];
            if (!exact(f, {"x", "y", "z"}) || !f["x"].is_number() || !f["y"].is_number() || !f["z"].is_number()) { fail("invalid_message"); return; }
            pose.fire = {f["x"].get<double>(), f["y"].get<double>(), f["z"].get<double>()};
        }
        if (armed) {
            pose.weapon = msg["weapon"].get<std::string>();
            if (pose.weapon.size() != 8 || pose.weapon.find_first_not_of("0123456789abcdef") != std::string::npos) { fail("invalid_message"); return; }
        }
        if (!ready) { fail("not_ready"); return; }
        auto code = app->world.pose(id, seq, pose);
        if (!code.empty()) { fail(code, code == "unknown_player" ? "connection_lost" : "protocol_error"); return; }
        last_command = Clock::now();
        return;
    }
    if (respawn) {
        if (!exact(msg, {"type", "seq", "destination"}) || !sequence(msg["seq"], seq) ||
            !msg["destination"].is_string() || msg["destination"] != "airport") { fail("invalid_message"); return; }
    } else if (type == "input") {
        if (!exact(msg, {"type", "seq", "movement"}) || !sequence(msg["seq"], seq) || !exact(msg["movement"], {"x", "y"}) ||
            !msg["movement"]["x"].is_number() || !msg["movement"]["y"].is_number()) { fail("invalid_message"); return; }
        x = msg["movement"]["x"].get<double>(); y = msg["movement"]["y"].get<double>();
    } else { fail("invalid_message"); return; }
    if (!ready) { fail("not_ready"); return; }
    if (!respawn && (!std::isfinite(x) || !std::isfinite(y) || std::abs(x) > 1 || std::abs(y) > 1)) { fail("invalid_input"); return; }
    std::string code = app->world.command(id, seq, respawn, static_cast<float>(x), static_cast<float>(y));
    if (!code.empty()) { fail(code, code == "unknown_player" ? "connection_lost" : "protocol_error"); return; }
    last_command = Clock::now();
}
void Session::identify(std::string player_name) {
    const bool accounts = app->accounts != App::Accounts::off;
    admitting = true;
    auto self = shared_from_this();
    auto guard = asio::make_work_guard(app->io);
    asio::post(app->workers, [self, player_name, accounts, guard = std::move(guard)] {
        std::string code;
        try {
            // With accounts off only the bans by address count: nicknames prove nothing.
            code = self->app->storage.authenticate(accounts ? player_name : std::string("\x01"), accounts ? self->identity : std::string(),
                                                   self->ip, accounts && self->app->accounts == App::Accounts::required);
        } catch (const std::exception& e) {
            std::cerr << std::string("account check failed: ") + e.what() + "\n";
            code = "storage_unavailable";
        }
        asio::post(self->app->io, [self, player_name, accounts, code, guard = std::move(guard)] {
            if (self->closing || self->finalized) return;
            if (!code.empty()) { self->fail(code); return; }
            // Cheap refusal before the script is asked; reserve_join decides.
            if (accounts && self->identity.empty() && !self->app->world.find_names(vita::name_key(player_name)).empty()) {
                self->fail("name_in_use"); return;
            }
            self->admit(player_name);
        });
    });
}
void Session::admit(std::string name) {
        if (app->host) {
            admitting = true;
            auto self = shared_from_this();
            app->host->admit(room, name, app->world.visible_in_room(room), [self, name](bool available, bool allow, const std::string& why) {
                if (self->closing || self->finalized) return;
                if (!available) { std::cerr << "script host unavailable for admission\n"; self->fail("gamemode_unavailable"); return; }
                if (!allow) { std::cerr << "gamemode denied join: " + why + "\n"; self->fail("join_denied"); return; }
                self->reserve_join(name);
            });
            return;
        }
        if (app->admission) {
            admitting = true;
            auto self = shared_from_this();
            auto bridge = app->admission;
            auto request = vita::scripting::Admission{room, name, static_cast<std::uint32_t>(app->world.visible_in_room(room))};
            asio::post(app->workers, [self, bridge, request, name] {
                auto result = bridge->admit(request);
                asio::post(self->app->io, [self, result = std::move(result), name] {
                    if (self->closing || self->finalized) return;
                    if (!result.ok()) { std::cerr << "gamemode admission failed: " << result.error << '\n'; self->fail("gamemode_unavailable"); return; }
                    if (!result.decision.allow) { self->fail("join_denied"); return; }
                    self->reserve_join(name);
                    // reserve_join resumes reads after the session insert finishes.
                });
            });
            return;
        }
        reserve_join(name);
}
void Session::reserve_join(std::string name) {
    std::string new_id;
    if (app->accounts != App::Accounts::off) {
        // Here, with nothing asynchronous before the reservation: two joins cannot both pass,
        // and an old session only falls for one that the script accepted.
        for (const auto& other : app->world.find_names(vita::name_key(name))) {
            // The owner coming back after a dropped connection takes the place of the old session.
            if (identity.empty()) { fail("name_in_use"); return; }
            app->replace(other);
        }
    }
    auto code = app->world.reserve(room, name, new_id, 0);
    if (!code.empty()) { fail(code); return; }
    id = new_id;
    ++app->metrics.joins;
    app->world.set_version(id, static_cast<std::uint32_t>(version));
    if (app->accounts != App::Accounts::off && !identity.empty()) app->world.set_identified(id);
    admitting = true;
    insert_pending = true;
    auto self = shared_from_this();
    auto saved_id = id; auto saved_room = room;
    // Keep io.run alive through the insert completion, including during SIGTERM.
    auto guard = asio::make_work_guard(app->io);
    asio::post(app->workers, [self, saved_id, saved_room, name, guard = std::move(guard)] {
        bool ok = true;
        try { self->app->storage.connected(saved_id, saved_room, name); }
        catch (const std::exception& e) { ok = false; std::cerr << "session insert failed: " << e.what() << '\n'; }
        asio::post(self->app->io, [self, ok, guard = std::move(guard)] {
            self->insert_pending = false;
            if (self->finalized) {
                if (ok && self->pending_cleanup) {
                    auto saved = std::move(*self->pending_cleanup);
                    auto why = self->reason;
                    auto storage = &self->app->storage;
                    asio::post(self->app->workers, [storage, saved = std::move(saved), why] {
                        try { storage->disconnected(saved, why); }
                        catch (const std::exception& e) { std::cerr << "session finalization failed: " << e.what() << '\n'; }
                    });
                }
                return;
            }
            if (!ok) {
                self->app->world.remove(self->id, "connection_lost"); self->id.clear();
                self->fail("storage_unavailable", "connection_lost"); return;
            }
            if (self->closing) return;
            self->reserved_at = Clock::now();
            json welcome = {{"type", "welcome"}, {"version", self->version}, {"player_id", self->id}, {"room", self->room}, {"tick_hz", 20},
                {"respawn_point", {{"destination", "airport"}, {"position", {{"x", 0.0}, {"y", 0.0}}},
                    {"coordinate_space", "simulation"}, {"engine_coordinates_verified", false}}}, {"ready_timeout_ms", self->app->ready_timeout.count()}};
            if (self->version >= 5) {
                // Configured by the operator from evidence (VITA_AIRPORT_ENGINE); null when absent.
                const auto& airport = self->app->world.engine_airport();
                welcome["engine_respawn_point"] = airport ? json{{"destination", "airport"}, {"coordinate_space", "engine"},
                    {"pose", vita::pose_json(*airport)}} : json(nullptr);
                // VITA_STORY_COMPLETE: the bridge applies it in the game (tools/game_story.py); "game" leaves the save alone.
                welcome["story"] = self->app->story_complete ? "completed" : "game";
            }
            self->queue(std::move(welcome));
            self->admitting = false;
            if (!self->closing) self->read();
        });
    });
}
void Session::pulse() {
    if (closing) return;
    auto now = Clock::now();
    if (id.empty() && now - reserved_at > 5s) { fail("join_required"); return; }
    if (!id.empty() && !ready && now - reserved_at > app->ready_timeout) { fail("preparation_timeout", "timeout"); return; }
    if (ready) {
        if (now - last_command > 10s) { fail("idle_timeout", "timeout"); return; }
        std::vector<json> messages;
        std::string code;
        messages = app->world.outbound(id, code);
        if (!code.empty()) { fail(code, "connection_lost"); return; }
        for (auto& message : messages) {
            queue(std::move(message));
            if (closing) return;
        }
    }
    timer.expires_after(50ms);
    auto self = shared_from_this();
    timer.async_wait([self](beast::error_code ec) { if (!ec) self->pulse(); });
}
void Session::queue(json message) {
    if (closing) return;
    ++app->metrics.messages_out;
    if (writes.size() >= 256) { fail("event_backlog", "connection_lost"); return; }
    writes.push_back(message.dump());
    app->metrics.bytes_out += writes.back().size();
    if (!writing) write();
}
void Session::write() {
    if (writes.empty()) {
        writing = false;
        if (closing) {
            auto self = shared_from_this();
            beast::get_lowest_layer(socket).expires_after(2s);
            socket.async_close(ws::close_code::normal, [self](beast::error_code) { self->finish(); });
        }
        return;
    }
    writing = true;
    socket.text(true);
    auto self = shared_from_this();
    socket.async_write(asio::buffer(writes.front()), [self](beast::error_code ec, std::size_t) {
        if (ec) {
            if (!self->finalized && ec != asio::error::operation_aborted)
                std::cerr << "write failed: " << self->id << ": " << ec.message() << '\n';
            if (!self->closing) self->reason = "connection_lost";
            self->finish(); return;
        }
        self->writes.pop_front(); self->write();
    });
}
void Session::fail(const std::string& code, const std::string& why) {
    if (closing) return;
    closing = true; reason = why; timer.cancel();
    app->metrics.refused(code);
    // Discard queued snapshots; the fatal error is the next frame.
    if (writing && writes.size() > 1) writes.erase(std::next(writes.begin()), writes.end());
    if (!writing) writes.clear();
    writes.push_back(json{{"type", "error"}, {"code", code}}.dump());
    if (!writing) write();
}
void Session::finish() {
    if (finalized) return;
    finalized = true; closing = true; timer.cancel();
    beast::error_code ec;
    beast::get_lowest_layer(socket).socket().close(ec);
    if (!id.empty()) {
        if (app->host) app->host->forget(id);
        if (auto player = app->world.remove(id, reason)) {
            std::cerr << "player disconnected: " << id << " reason=" << reason << '\n';
            if (insert_pending) pending_cleanup = std::move(*player);
            else {
                auto storage = &app->storage; auto saved = *player; auto why = reason;
                asio::post(app->workers, [storage, saved, why] {
                    try { storage->disconnected(saved, why); }
                    catch (const std::exception& e) { std::cerr << "session finalization failed: " << e.what() << '\n'; }
                });
            }
        }
    }
    slot.reset();
}
void Session::shutdown() { if (!closing) fail("server_shutdown", "shutdown"); }

struct HttpConnection : std::enable_shared_from_this<HttpConnection> {
    beast::tcp_stream stream;
    beast::flat_buffer buffer;
    http::request<http::string_body> request;
    std::optional<http::response<http::string_body>> response;
    std::shared_ptr<App> app;
    std::shared_ptr<void> slot;
    std::string ip;
    HttpConnection(tcp::socket&& socket, std::shared_ptr<App> app_, std::shared_ptr<void> slot_)
        : stream(std::move(socket)), app(std::move(app_)), slot(std::move(slot_)) {}
    void start() {
        beast::error_code unknown;
        if (auto end = stream.socket().remote_endpoint(unknown); !unknown) {
            auto address = end.address();
            if (address.is_v6() && address.to_v6().is_v4_mapped()) address = asio::ip::make_address_v4(asio::ip::v4_mapped, address.to_v6());
            ip = address.to_string();
        }
        stream.expires_after(5s);
        auto self = shared_from_this();
        http::async_read(stream, buffer, request, [self](beast::error_code ec, std::size_t) { if (!ec) self->route(); });
    }
    void route() {
        if (app->trust_proxy && vita::loopback(ip)) {
            // Only a proxy on this machine may speak for somebody else's address.
            const auto header = std::string(request["X-Forwarded-For"]);
            const auto comma = header.rfind(',');
            auto last = comma == std::string::npos ? header : header.substr(comma + 1);
            last.erase(0, last.find_first_not_of(' '));
            beast::error_code bad;
            const auto address = asio::ip::make_address(last, bad);
            if (!bad) ip = address.to_string();
        }
        if (request.target() == "/v1/ws" && ws::is_upgrade(request) && !app->stopping) {
            auto place = app->limits.enter(ip, Clock::now());
            if (!place) { app->metrics.refused("origin_limit"); respond(http::status::too_many_requests, "", "text/plain"); return; }
            // The place by origin lives exactly as long as the connection slot.
            auto held = std::make_shared<std::pair<std::shared_ptr<void>, std::shared_ptr<void>>>(std::move(slot), std::move(place));
            auto session = std::make_shared<Session>(std::move(stream), app, std::static_pointer_cast<void>(held));
            session->ip = ip;
            {
                std::lock_guard lock(app->sessions_mutex);
                app->sessions.erase(std::remove_if(app->sessions.begin(), app->sessions.end(),
                    [](const auto& weak) { return weak.expired(); }), app->sessions.end());
                app->sessions.push_back(session);
            }
            session->start(std::move(request));
            return;
        }
        auto status = http::status::not_found;
        std::string body;
        std::string content_type = "text/plain";
        if (request.method() == http::verb::get) {
            if (request.target() == "/healthz") { status = http::status::ok; body = "ok"; }
            else if (request.target() == "/readyz") { status = app->storage.ready() ? http::status::ok : http::status::service_unavailable; }
            else if (request.target() == "/v1/status") { status = http::status::ok; body = app->status().dump(); content_type = "application/json"; }
            else if (request.target() == "/v1/start-save" && !app->start_save.empty()) {
                status = http::status::ok; body = app->start_save; content_type = "application/octet-stream";
            }
        }
        if (request.target().starts_with("/v1/admin/") || request.target() == "/v1/metrics") {
            const std::string bearer = "Bearer ", given(request[http::field::authorization]);
            if (app->admin_token.empty()) status = http::status::not_found;
            else if (app->limits.blocked(ip, Clock::now())) status = http::status::too_many_requests;
            else if (given.rfind(bearer, 0) != 0 || !vita::same_secret(given.substr(bearer.size()), app->admin_token)) {
                app->limits.failed(ip, Clock::now());
                status = http::status::unauthorized;
            } else if (request.target() == "/v1/metrics") {
                status = http::status::ok; body = app->metrics_text();
                content_type = "text/plain; version=0.0.4";
            } else {
                json out;
                const auto error = app->admin(request, out);
                status = error.empty() ? http::status::ok : error == "not_found" ? http::status::not_found : http::status::bad_request;
                body = (error.empty() ? out : json{{"error", error}}).dump();
                content_type = "application/json";
            }
        }
        respond(status, std::move(body), content_type);
    }
    void respond(http::status status, std::string body, const std::string& content_type) {
        response.emplace(status, request.version());
        response->set(http::field::content_type, content_type);
        response->keep_alive(false); response->body() = std::move(body); response->prepare_payload();
        auto self = shared_from_this();
        http::async_write(stream, *response, [self](beast::error_code, std::size_t) {
            beast::error_code ec; self->stream.socket().shutdown(tcp::socket::shutdown_both, ec);
        });
    }
};
void App::accept() {
    auto self = shared_from_this();
    acceptor.async_accept([self](beast::error_code ec, tcp::socket socket) {
        if (!ec && !self->stopping) {
            if (self->connections.load() < max_connections) {
                ++self->connections;
                auto slot = std::shared_ptr<void>(self.get(), [self](void*) { --self->connections; });
                std::make_shared<HttpConnection>(std::move(socket), self, std::move(slot))->start();
            } else { beast::error_code ignored; socket.close(ignored); }
        }
        if (!self->stopping && self->acceptor.is_open()) self->accept();
    });
}
json App::players_json() {
    json out = json::array();
    std::lock_guard lock(sessions_mutex);
    for (auto& weak : sessions) {
        auto session = weak.lock();
        if (!session || session->id.empty() || session->finalized) continue;
        out.push_back({{"id", session->id}, {"name", session->name}, {"room", session->room}, {"ip", session->ip},
            {"version", session->version}, {"ready", session->ready},
            {"identified", accounts != Accounts::off && !session->identity.empty()}});
    }
    return out;
}
// Error code, or "". Trusted: the caller already proved VITA_ADMIN_TOKEN.
std::string App::admin(const http::request<http::string_body>& request, json& out) {
    const std::string target(request.target());
    const auto op = target.substr(std::string("/v1/admin/").size());
    if (request.method() == http::verb::get) {
        if (op == "players") { out = players_json(); return ""; }
        if (op == "bans") { out = storage.bans(); return ""; }
        return "not_found";
    }
    if (request.method() != http::verb::post) return "not_found";
    const json a = json::parse(request.body(), nullptr, false);
    if (!a.is_object()) return "invalid_json";
    auto text = [&](const char* key) { return a.contains(key) && a[key].is_string() ? a[key].get<std::string>() : std::string(); };
    auto session_of = [&](const std::string& player) -> std::shared_ptr<Session> {
        std::lock_guard lock(sessions_mutex);
        for (auto& weak : sessions) if (auto session = weak.lock(); session && !session->finalized && session->id == player) return session;
        return nullptr;
    };
    out = {{"ok", true}};
    if (op == "kick") return world.kick(text("id")) ? "" : "unknown_player";
    if (op == "message") {
        std::size_t n = 0;
        for (const auto& [player, p] : world.players())
            if (text("room").empty() || p.room == text("room")) n += world.gamemode_message(p.room, player, text("text"));
        out = {{"delivered", n}};
        return "";
    }
    if (op == "ban" || op == "unban") {
        // Without accounts a nickname proves nothing and a ban on it would never be looked at.
        const bool named = accounts != Accounts::off;
        if (op == "ban" && !named && !text("account").empty()) return "accounts_off";
        std::vector<std::pair<std::string, std::string>> targets;
        if (!text("account").empty()) targets.emplace_back("account", text("account"));
        if (!text("ip").empty()) targets.emplace_back("ip", text("ip"));
        if (auto player = text("id"); !player.empty()) {
            auto session = session_of(player);
            if (!session) return "unknown_player";
            // A guest's nickname belongs to nobody: ban the address instead.
            if (!named || session->identity.empty()) targets.emplace_back("ip", session->ip);
            else targets.emplace_back("account", session->name);
        }
        if (targets.empty()) return "invalid_target";
        if (a.contains("minutes") && !a["minutes"].is_number_integer()) return "invalid_minutes";
        bool done = true;
        for (const auto& [kind, value] : targets)
            done = (op == "ban" ? storage.ban(kind, value, a.value("minutes", std::int64_t{0}), text("reason")) : storage.unban(kind, value)) && done;
        if (!done) return op == "ban" ? "invalid_target" : "not_banned";
        if (op == "ban") {
            std::vector<std::string> out_now;
            {
                std::lock_guard lock(sessions_mutex);
                for (auto& weak : sessions) {
                    auto session = weak.lock();
                    if (!session || session->id.empty()) continue;
                    for (const auto& [kind, value] : targets)
                        if (kind == "ip" ? session->ip == value : vita::name_key(session->name) == vita::name_key(value)) out_now.push_back(session->id);
                }
            }
            for (const auto& player : out_now) world.kick(player);
            out["kicked"] = out_now.size();
        }
        return "";
    }
    if (op == "release") return storage.release_name(text("account")) ? "" : "unknown_account";
    if (op == "backup") {
        std::string name;
        auto error = backup_now(name);
        out["file"] = name;
        return error;
    }
    return "not_found";
}
std::string App::metrics_text() {
    auto [players, rooms] = world.counts();
    std::size_t entities = 0;
    for (const auto& [_, room] : world.shared_rooms()) entities += room.entities().size();
    return metrics.text({{"vita_players", players}, {"vita_rooms", rooms}, {"vita_entities", entities},
        {"vita_connections", connections.load()}, {"vita_script_host_up", host && host->running() ? 1 : 0}});
}
std::string App::backup_now(std::string& name) {
    if (backup_dir.empty()) return "backup_not_configured";
    std::error_code ec;
    std::filesystem::create_directories(backup_dir, ec);
    const auto now = std::chrono::system_clock::to_time_t(std::chrono::system_clock::now());
    char stamp[32];
    std::tm parts{};
#ifdef _WIN32
    gmtime_s(&parts, &now);
#else
    gmtime_r(&now, &parts);
#endif
    std::strftime(stamp, sizeof stamp, "vita-%Y%m%dT%H%M%SZ.db", &parts);
    const auto file = backup_dir / stamp;
    auto partial = file;
    partial += ".part";
    std::filesystem::remove(partial, ec);
    if (auto error = storage.backup(vita::platform::text(partial)); !error.empty()) { std::filesystem::remove(partial, ec); return error; }
    std::filesystem::rename(partial, file, ec);
    if (ec) return "rename_failed";
    name = stamp;
    ++metrics.backups;
    std::vector<std::filesystem::path> old;
    for (const auto& entry : std::filesystem::directory_iterator(backup_dir, ec)) {
        const auto n = vita::platform::text(entry.path().filename());
        if (n.rfind("vita-2", 0) == 0 && n.size() == 24 && n.ends_with(".db")) old.push_back(entry.path());
    }
    std::sort(old.begin(), old.end());
    while (old.size() > backup_keep) { std::filesystem::remove(old.front(), ec); old.erase(old.begin()); }
    return "";
}
void App::schedule_backup() {
    if (backup_every.count() == 0 || stopping) return;
    backup_timer.expires_after(backup_every);
    auto self = shared_from_this();
    backup_timer.async_wait([self](beast::error_code ec) {
        if (ec || self->stopping) return;
        asio::post(self->workers, [self] {
            std::string name;
            const auto error = self->backup_now(name);
            std::cerr << (error.empty() ? "backup written: " + name + "\n" : "backup failed: " + error + "\n");
        });
        self->schedule_backup();
    });
}
using vita::platform::env;

// The configuration file: VITA_CONFIG ("none": no file), else vita-server.env beside the program
// (written on the first start, unless the token already comes from the environment).
void configure() {
    namespace platform = vita::platform;
    if (platform::has_env("VITA_CONFIG")) {
        const auto file = platform::env("VITA_CONFIG");
        if (!file.empty() && file != "none") platform::load_config(platform::path(file));
        return;
    }
    const auto file = platform::executable_dir() / "vita-server.env";
    if (!std::filesystem::exists(file)) {
        if (platform::has_env("VITA_JOIN_TOKEN")) return;
        platform::create_config(file);
        std::cerr << "created " << platform::text(file) << '\n';
    }
    platform::load_config(file);
}

// Gamemode files live beside the program.
std::string gamemode_file(const char* relative) {
    return vita::platform::text(vita::platform::executable_dir() / "gamemodes" / relative);
}

// Stops the server when its input closes: the clean stop for whoever started it
// hidden, since Windows has no SIGTERM.
void stop_on_input_end(asio::io_context& io, std::shared_ptr<App> app) {
    std::thread([&io, app = std::move(app)]() mutable {
        char buffer[64];
        while (std::fread(buffer, 1, sizeof buffer, stdin) > 0) {}
        asio::post(io, [app = std::move(app)] { app->stop(); });
    }).detach();
}
} // namespace

int main() {
#ifdef _WIN32
    SetConsoleOutputCP(CP_UTF8);
#endif
    try {
        configure();
        const auto token = env("VITA_JOIN_TOKEN");
        if (token.size() < 24) throw std::runtime_error("VITA_JOIN_TOKEN must contain at least 24 characters");
        const auto mode = env("VITA_STORAGE", "sqlite");
        if (mode != "memory" && mode != "sqlite") throw std::runtime_error("VITA_STORAGE must be sqlite or memory");
        auto database = mode == "memory" ? std::string{} :
            env("VITA_DATABASE", vita::platform::text(vita::platform::executable_dir() / "vita.db"));
        if (mode == "sqlite" && database.empty()) throw std::runtime_error("VITA_DATABASE must name a file");
        const auto bind = env("VITA_BIND", "127.0.0.1:7788");
        auto separator = bind.rfind(':');
        if (separator == std::string::npos) throw std::runtime_error("VITA_BIND must be address:port");
        asio::io_context io;
        tcp::resolver resolver(io);
        auto endpoints = resolver.resolve(bind.substr(0, separator), bind.substr(separator + 1));
        auto app = std::make_shared<App>(io, endpoints.begin()->endpoint(), token, std::move(database));
        const auto flag = env("VITA_PUBLIC", "0");
        if (flag != "0" && flag != "1") throw std::runtime_error("VITA_PUBLIC must be 0 or 1");
        app->open = flag == "1";
        app->admin_token = env("VITA_ADMIN_TOKEN");
        if (!app->admin_token.empty() && app->admin_token.size() < 24) throw std::runtime_error("VITA_ADMIN_TOKEN must contain at least 24 characters");
        // An open server keeps nicknames from being taken over unless told otherwise.
        const auto accounts = env("VITA_ACCOUNTS", app->open ? "optional" : "off");
        if (accounts == "required") app->accounts = App::Accounts::required;
        else if (accounts == "optional") app->accounts = App::Accounts::optional;
        else if (accounts != "off") throw std::runtime_error("VITA_ACCOUNTS must be off, optional, or required");
        if (const auto file = env("VITA_ROOMS_FILE"); !file.empty()) {
            std::ifstream in(vita::platform::path(file));
            const auto config = json::parse(in, nullptr, false);
            if (!config.is_object() || !config.contains("rooms") || !config["rooms"].is_object())
                throw std::runtime_error("VITA_ROOMS_FILE must be a JSON file with a \"rooms\" object");
            for (auto it = config["rooms"].begin(); it != config["rooms"].end(); ++it) {
                if (!vita::valid_room(it.key()) || !it->is_object() || !it->contains("token") || !(*it)["token"].is_string() ||
                    (*it)["token"].get<std::string>().size() < 24) throw std::runtime_error("VITA_ROOMS_FILE: room " + it.key() + " needs a token of 24+ characters");
                app->room_tokens[it.key()] = (*it)["token"].get<std::string>();
            }
        }
        const auto story = env("VITA_STORY_COMPLETE", "0");
        if (story != "0" && story != "1") throw std::runtime_error("VITA_STORY_COMPLETE must be 0 or 1");
        app->story_complete = story == "1";
        if (const auto folder = env("VITA_START_SAVE"); !folder.empty()) {
            app->start_save = vita::pack_start_save(vita::platform::path(folder));
            app->start_save_sha256 = vita::sha256_hex(app->start_save);
        }
        app->trust_proxy = env("VITA_TRUST_PROXY", "0") == "1";
        app->limits.configure(std::stoul(env("VITA_MAX_PER_IP", "16")), std::stoul(env("VITA_JOINS_PER_MINUTE", "40")),
            env("VITA_LIMIT_LOOPBACK", "0") == "1");
        app->backup_dir = vita::platform::path(env("VITA_BACKUP_DIR"));
        app->backup_every = std::chrono::minutes(std::stoul(env("VITA_BACKUP_MINUTES", "0")));
        app->backup_keep = std::max(1UL, std::stoul(env("VITA_BACKUP_KEEP", "7")));
        if (app->backup_every.count() != 0 && app->backup_dir.empty()) throw std::runtime_error("VITA_BACKUP_MINUTES needs VITA_BACKUP_DIR");
        app->server_name = env("VITA_SERVER_NAME", "VITA");
        app->server_description = env("VITA_SERVER_DESCRIPTION");
        app->lobby = env("VITA_LOBBY", "amigos");
        // JSON cannot carry malformed UTF-8: an unchecked value would break every /v1/status.
        if (!vita::valid_label(app->server_name, 1, 48)) throw std::runtime_error("VITA_SERVER_NAME must be 1..48 characters");
        if (!vita::valid_label(app->server_description, 0, 160)) throw std::runtime_error("VITA_SERVER_DESCRIPTION must be at most 160 characters");
        if (!vita::valid_room(app->lobby)) throw std::runtime_error("VITA_LOBBY must be a valid room name");
        if (const auto directory = env("VITA_DIRECTORY_URL"); !directory.empty())
            app->announcer = std::make_shared<vita::Announcer>(io, vita::parse_directory(directory),
                env("VITA_PUBLIC_ADDRESS"), vita::parse_public_port(env("VITA_PUBLIC_PORT", bind.substr(separator + 1))));
        const auto ready_ms = std::stoll(env("VITA_READY_TIMEOUT_MS", "300000"));
        if (ready_ms < 100 || ready_ms > 3600000) throw std::runtime_error("VITA_READY_TIMEOUT_MS must be 100..3600000");
        app->ready_timeout = std::chrono::milliseconds(ready_ms);
        // Engine airport for v5 respawns: "x,y,z,heading" in game world units.
        if (const auto airport = env("VITA_AIRPORT_ENGINE"); !airport.empty()) {
            vita::EnginePose point;
            char extra = 0;
            if (std::sscanf(airport.c_str(), "%lf,%lf,%lf,%lf%c", &point.x, &point.y, &point.z, &point.heading, &extra) != 4 ||
                !vita::valid_pose(point)) throw std::runtime_error("VITA_AIRPORT_ENGINE must be x,y,z,heading within engine bounds");
            app->world.set_engine_airport(point);
        }
        // Shared world each room starts with (protocol v8): {"rooms":{"*":{...},"name":{...}}}.
        if (const auto file = env("VITA_WORLD_FILE"); !file.empty()) {
            std::ifstream in(vita::platform::path(file));
            const auto config = json::parse(in, nullptr, false);
            if (!config.is_object() || !config.contains("rooms") || !config["rooms"].is_object())
                throw std::runtime_error("VITA_WORLD_FILE must be a JSON file with a \"rooms\" object");
            for (auto it = config["rooms"].begin(); it != config["rooms"].end(); ++it)
                if (auto error = app->world.set_room_defaults(it.key() == "*" ? "" : it.key(), *it); !error.empty())
                    throw std::runtime_error("VITA_WORLD_FILE: room " + it.key() + ": " + error);
        }
        const auto radius = std::stod(env("VITA_STREAM_RADIUS", "0"));
        if (!(radius == 0 || (radius >= 50 && radius <= 20000))) throw std::runtime_error("VITA_STREAM_RADIUS must be 0 or 50..20000");
        app->world.set_stream_radius(radius);
        for (auto version : app->storage.initialize()) std::cerr << "applied migration " << version << '\n';
        if (auto orphans = app->storage.reconcile_orphans())
            std::cerr << orphans << " session(s) left open by a previous process marked server_restart\n";
        // Plausibility policy for client-reported poses; see authority.hpp.
        const auto policy = env("VITA_POSE_POLICY", "off");
        if (policy != "off" && policy != "report" && policy != "enforce") throw std::runtime_error("VITA_POSE_POLICY must be off, report, or enforce");
        const auto max_speed = std::stod(env("VITA_MAX_SPEED", "120"));
        if (!(max_speed >= 1 && max_speed <= 2000)) throw std::runtime_error("VITA_MAX_SPEED must be 1..2000 (world units per second)");
        app->world.set_pose_policy(policy == "enforce" ? vita::PosePolicy::enforce :
            policy == "report" ? vita::PosePolicy::report : vita::PosePolicy::off, max_speed);
        const auto gamemode = env("VITA_GAMEMODE", "none");
        std::string gamemode_path;
        std::vector<std::string> argv;
        if (gamemode == "js") argv = {vita::platform::find_program(env("VITA_NODE", "node")), gamemode_file("js/runner.mjs"),
            env("VITA_JS_GAMEMODE", gamemode_file("js/arena.mjs"))};
        else if (gamemode == "csharp") argv = {vita::platform::find_program(env("VITA_DOTNET", "dotnet")), gamemode_file("csharp/Runner/Runner.dll"),
            env("VITA_CSHARP_ASSEMBLY", gamemode_file("csharp/PrivateLobby/PrivateLobby.dll"))};
        else if (gamemode == "csharp-host") {
            const auto timeout_ms = std::stoll(env("VITA_COMMAND_TIMEOUT_MS", "10000"));
            if (timeout_ms < 100 || timeout_ms > 60000) throw std::runtime_error("VITA_COMMAND_TIMEOUT_MS must be 100..60000");
            gamemode_path = env("VITA_CSHARP_ASSEMBLY", gamemode_file("csharp/Sandbox/Sandbox.dll"));
            app->host = std::make_shared<vita::ScriptHost>(io, app->workers, app->world, app->storage,
                std::vector<std::string>{vita::platform::find_program(env("VITA_DOTNET", "dotnet")), gamemode_file("csharp/Host/Host.dll"),
                    gamemode_path},
                std::chrono::milliseconds(timeout_ms));
            app->world.set_event_sink(app->host);
            app->host->start();
        }
        else if (gamemode != "none") throw std::runtime_error("VITA_GAMEMODE must be js, csharp, csharp-host, or none");
        if (!argv.empty()) gamemode_path = argv.back();
        std::cerr << "gamemode: " << gamemode;
        if (!gamemode_path.empty()) std::cerr << " (" << gamemode_path << ')';
        std::cerr << '\n';
        if (!argv.empty()) {
            auto storage_call = [store = &app->storage, gamemode](const std::string& room, const std::string& operation,
                    const std::string& key, const std::string& json, std::int64_t expected_revision) {
                vita::scripting::StorageReply reply;
                const auto scope = "room:" + room;
                if (operation == "get") {
                    auto value = store->gamemode_get(gamemode, scope, key);
                    if (value) { reply.found = true; reply.json = value->value.dump(); reply.revision = value->revision; }
                } else if (operation == "put") {
                    auto revision = store->gamemode_put(gamemode, scope, key,
                        nlohmann::json::parse(json), expected_revision);
                    if (revision) { reply.found = true; reply.revision = *revision; }
                } else throw std::invalid_argument("unknown storage operation");
                return reply;
            };
            app->admission = std::make_shared<vita::scripting::Bridge>(std::move(argv),
                std::chrono::milliseconds(2000), std::move(storage_call));
            app->world.set_event_sink(std::make_shared<ScriptEvents>(app->scripts, app->io, app->world, app->admission));
        }
        app->signals.add(SIGINT);
        app->signals.add(SIGTERM);
#ifdef _WIN32
        app->signals.add(SIGBREAK);  // Ctrl+Break and the console window closing
#endif
        if (env("VITA_STOP_ON_STDIN") == "1") stop_on_input_end(io, app);
        app->signals.async_wait([app](beast::error_code ec, int) { if (!ec) app->stop(); });
        app->tick(); app->accept();
        app->schedule_backup();
        if (app->announcer) app->announcer->start();
        std::cerr << "VITA native server listening on " << bind << "; game adapter unavailable\n";
        io.run();
        // Pending session finalizations run on the pool; wait for them.
        app->workers.join();
        app->scripts.join();
        if (app->host) app->host->join();
        std::cerr << "VITA native server stopped" << '\n';
        return 0;
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
#ifdef _WIN32
        // Started by double click, the window would close before the message is read.
        DWORD processes[2];
        if (GetConsoleProcessList(processes, 2) == 1) {
            std::cerr << "Pressione Enter para fechar.\n";
            std::cin.get();
        }
#endif
        return 1;
    }
}
