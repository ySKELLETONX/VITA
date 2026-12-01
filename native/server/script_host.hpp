#pragma once
// Connects World, Storage and game clients (protocol v7) to the persistent
// script host. Public methods run on the I/O thread unless noted.
#include "storage.hpp"
#include "world.hpp"
#include "../scripting/host_process.hpp"

#include <boost/asio.hpp>

#include <algorithm>
#include <functional>
#include <iostream>
#include <memory>
#include <set>

namespace vita {
class ScriptHost final : public EventSink, public std::enable_shared_from_this<ScriptHost> {
 public:
  static constexpr uint32_t game_protocol = 7;
  static constexpr std::size_t max_pending_per_player = 32, max_command_bytes = 3072;
  using AdmitCallback = std::function<void(bool available, bool allow, std::string reason)>;

  ScriptHost(boost::asio::io_context& io, boost::asio::thread_pool& workers, World& world, Storage& storage,
             std::vector<std::string> argv, std::chrono::milliseconds command_timeout)
      : io_(io), workers_(workers), world_(world), storage_(storage), argv_(std::move(argv)),
        command_timeout_(command_timeout), timer_(io) {}

  void start() {
    std::weak_ptr<ScriptHost> weak = shared_from_this();
    process_ = std::make_unique<scripting::HostProcess>(
        argv_,
        [weak, &io = io_](std::uint64_t g, std::string line) {
          boost::asio::post(io, [weak, g, line = std::move(line)] { if (auto s = weak.lock()) s->on_line(g, line); });
        },
        [weak, &io = io_](std::uint64_t g, bool up) {
          boost::asio::post(io, [weak, g, up] { if (auto s = weak.lock()) s->on_state(g, up); });
        });
    process_->start();
    poll();
  }
  void stop() {
    stopping_ = true;
    timer_.cancel();
    fail_admissions();
  }
  // After io.run() returned.
  void join() { process_.reset(); }
  bool running() const { return up_; }

  void admit(const std::string& room, const std::string& name, std::size_t visible, AdmitCallback done) {
    const auto id = ++next_id_;
    if (stopping_ || !send({{"t", "pre_join"}, {"id", id}, {"room", room}, {"name", name}, {"visible", visible},
                            {"capacity", room_capacity}})) {
      done(false, false, {});
      return;
    }
    admissions_[id] = {std::move(done), Clock::now() + std::chrono::seconds(2)};
  }
  void on_world_event(const WorldEvent& e) override {
    if (e.kind == WorldEvent::Kind::left) drop_player(e.player_id);
    const char* kind = e.kind == WorldEvent::Kind::joined ? "player_joined"
                       : e.kind == WorldEvent::Kind::left ? "player_left" : "respawn";
    Json frame = {{"t", kind}, {"room", e.room}, {"player", e.player_id}, {"name", e.name}, {"reason", e.reason},
                  {"tick", e.tick}, {"respawn_seq", e.respawn_seq}, {"spawn_epoch", e.spawn_epoch}};
    if (e.kind == WorldEvent::Kind::joined) {
      frame["ops"] = ops(e.player_id);
      auto it = world_.players().find(e.player_id);
      frame["identified"] = it != world_.players().end() && it->second.identified;
    }
    send(frame);
  }
  void on_pose_violation(const std::string& room, const std::string& id, double distance, double allowed,
                         bool rejected) override {
    send({{"t", "pose_violation"}, {"room", room}, {"player", id}, {"distance", distance}, {"allowed", allowed},
          {"rejected", rejected}});
  }
  void on_entity_event(const EntityEvent& e) override {
    send({{"t", "entity_event"}, {"room", e.room}, {"entity", e.entity}, {"event", e.event}, {"player", e.player},
          {"task_id", e.task_id}, {"amount", e.amount}});
  }
  void on_player_damage(const std::string& room, const std::string& from, const std::string& to, int amount) override {
    send({{"t", "player_damage"}, {"room", room}, {"from", from}, {"player", to}, {"amount", amount}});
  }
  void set_capabilities(const std::string& id, std::set<std::string> ops) {
    capabilities_[id] = std::move(ops);
    auto it = world_.players().find(id);
    if (it != world_.players().end() && it->second.active)
      send({{"t", "capabilities"}, {"player", id}, {"ops", this->ops(id)}});
  }
  void ui_event(const std::string& player, const std::string& screen, const std::string& element, const std::string& kind,
                const std::string& value) {
    send({{"t", "ui_event"}, {"player", player}, {"screen", screen}, {"element", element}, {"kind", kind}, {"value", value}});
  }
  // Sessions that close before `ready` never produce a world event.
  void forget(const std::string& id) { drop_player(id); }
  void game_result(const std::string& player, std::uint64_t id, bool ok, const std::string& error, const Json& value) {
    auto it = commands_.find(id);
    // A late answer after its timeout, or one for somebody else's command.
    if (it == commands_.end() || it->second.player != player) return;
    finish(it, ok, error, value);
  }

 private:
  struct Admission {
    AdmitCallback done;
    Clock::time_point deadline;
  };
  struct Command {
    std::uint64_t reply, generation;
    std::string player;
    Clock::time_point deadline;
  };
  using Commands = std::map<std::uint64_t, Command>;

  bool send(const Json& frame) {
    if (!up_) return false;
    std::string text;
    try { text = frame.dump(); } catch (const std::exception&) { return false; }
    return process_->send(generation_, std::move(text));
  }
  Json ops(const std::string& id) const {
    auto it = capabilities_.find(id);
    return it == capabilities_.end() ? Json::array() : Json(it->second);
  }
  void reply(std::uint64_t id, bool ok, const std::string& error, const Json& value = nullptr) {
    send({{"t", "result"}, {"id", id}, {"ok", ok}, {"error", error}, {"value", value}});
  }
  Commands::iterator finish(Commands::iterator it, bool ok, const std::string& error, const Json& value) {
    const auto c = it->second;
    auto next = commands_.erase(it);
    if (c.generation == generation_) reply(c.reply, ok, error, value);
    return next;
  }
  void drop_player(const std::string& id) {
    capabilities_.erase(id);
    for (auto it = commands_.begin(); it != commands_.end();)
      it = it->second.player == id ? finish(it, false, "player_left", nullptr) : std::next(it);
  }
  void on_state(std::uint64_t generation, bool up) {
    if (!up) {
      if (generation != generation_) return;
      up_ = false;
      fail_admissions();
      return;
    }
    generation_ = generation;
    up_ = true;
    Json players = Json::array();
    for (const auto& [id, p] : world_.players())
      if (p.active) players.push_back({{"id", id}, {"name", p.name}, {"room", p.room}, {"ops", ops(id)}, {"pose", pose(p)}, {"identified", p.identified}});
    send({{"t", "hello"}, {"host_version", 1}, {"players", players}, {"storage", storage_.kind()}});
    std::cerr << "script host started\n";
  }
  static Json pose(const Player& p) {
    if (!p.pose) return nullptr;
    return {{"x", p.pose->x}, {"y", p.pose->y}, {"z", p.pose->z}, {"heading", p.pose->heading}};
  }
  void fail_admissions() {
    auto waiting = std::move(admissions_);
    admissions_.clear();
    for (auto& [_, a] : waiting) a.done(false, false, {});
  }
  void poll() {
    timer_.expires_after(std::chrono::milliseconds(100));
    auto self = shared_from_this();
    timer_.async_wait([self](boost::system::error_code ec) {
      if (ec || self->stopping_) return;
      self->on_poll();
      self->poll();
    });
  }
  void on_poll() {
    const auto now = Clock::now();
    for (auto it = admissions_.begin(); it != admissions_.end();) {
      if (now < it->second.deadline) { ++it; continue; }
      auto done = std::move(it->second.done);
      it = admissions_.erase(it);
      done(false, false, {});
    }
    for (auto it = commands_.begin(); it != commands_.end();)
      it = now >= it->second.deadline ? finish(it, false, "timeout", nullptr) : std::next(it);
    if (++polls_ % 2) return;  // poses at 5 Hz, in bounded batches
    Json poses = Json::array();
    for (const auto& [id, p] : world_.players()) {
      if (!p.active || !p.pose) continue;
      poses.push_back({{"id", id}, {"pose", pose(p)}});
      if (poses.size() < 64) continue;
      send({{"t", "poses"}, {"players", poses}});
      poses = Json::array();
    }
    if (!poses.empty()) send({{"t", "poses"}, {"players", poses}});
  }
  static std::optional<std::string> str(const Json& j, const char* key) {
    auto it = j.find(key);
    return it != j.end() && it->is_string() ? std::optional(it->get<std::string>()) : std::nullopt;
  }
  void on_line(std::uint64_t generation, const std::string& line) {
    if (generation != generation_ || stopping_) return;
    const Json f = Json::parse(line, nullptr, false);
    const auto t = f.is_object() ? str(f, "t") : std::nullopt;
    if (!t) {
      std::cerr << "script host sent an invalid frame\n";
      return;
    }
    std::uint64_t id = 0;
    if (auto it = f.find("id"); it != f.end() && it->is_number_unsigned()) id = it->get<std::uint64_t>();
    if (*t == "decision") {
      auto it = admissions_.find(id);
      if (it == admissions_.end()) return;
      auto done = std::move(it->second.done);
      admissions_.erase(it);
      const bool allow = f.contains("allow") && f["allow"].is_boolean() && f["allow"].get<bool>();
      done(true, allow, str(f, "reason").value_or(""));
    } else if (*t == "message") {
      const auto player = str(f, "player"), text = str(f, "text");
      auto it = player ? world_.players().find(*player) : world_.players().end();
      const bool ok = text && it != world_.players().end() && world_.gamemode_message(it->second.room, *player, *text);
      reply(id, ok, ok ? "" : "not_delivered");
    } else if (*t == "kick") {
      const auto player = str(f, "player");
      const bool ok = player && world_.kick(*player);
      reply(id, ok, ok ? "" : "unknown_player");
    } else if (*t == "command") {
      command(id, f);
    } else if (*t == "storage_get" || *t == "storage_put") {
      storage(id, f, *t == "storage_put");
    } else if (*t == "world") {
      world_op(id, f);
    } else if (*t == "log") {
      if (auto text = str(f, "text")) std::cerr << "gamemode: " + *text + "\n";
    } else {
      std::cerr << "script host sent an unknown frame type\n";
    }
  }
  void command(std::uint64_t id, const Json& f) {
    const auto player = str(f, "player"), op = str(f, "op");
    if (!player || !op || !f.contains("args") || !f["args"].is_object()) return reply(id, false, "invalid_command");
    auto it = world_.players().find(*player);
    if (it == world_.players().end() || !it->second.active) return reply(id, false, "unknown_player");
    auto cap = capabilities_.find(*player);
    if (it->second.version < game_protocol || cap == capabilities_.end() || !cap->second.count(*op))
      return reply(id, false, "unsupported");
    std::size_t pending = 0;
    for (const auto& [_, c] : commands_) pending += c.player == *player;
    if (pending >= max_pending_per_player) return reply(id, false, "busy");
    const Json& args = f["args"];
    if (args.dump().size() > max_command_bytes) return reply(id, false, "too_large");
    std::optional<EnginePose> move;
    if (*op == "player.teleport") {
      for (const char* k : {"x", "y", "z", "heading"})
        if (!args.contains(k) || !args[k].is_number()) return reply(id, false, "invalid_command");
      move = EnginePose{args["x"].get<double>(), args["y"].get<double>(), args["z"].get<double>(), args["heading"].get<double>()};
      if (!valid_pose(*move)) return reply(id, false, "invalid_command");
    }
    const auto command_id = ++next_id_;
    if (!world_.push(it->second.room, *player, game_protocol,
                     {{"type", "game_command"}, {"tick", world_.tick()}, {"id", command_id}, {"op", *op}, {"args", args}}))
      return reply(id, false, "not_delivered");
    // The pose stream may already show the jump before the result arrives.
    if (move) world_.grant_move(*player, *move);
    commands_[command_id] = {id, generation_, *player, Clock::now() + command_timeout_};
  }
  // Shared world of a room (protocol v8).
  void world_op(std::uint64_t id, const Json& f) {
    const auto room = str(f, "room"), op = str(f, "op");
    if (!room || !op || !f.contains("args") || !f["args"].is_object()) return reply(id, false, "invalid_world");
    if (!world_.pin_shared(*room)) return reply(id, false, "invalid_room");
    auto& shared = world_.shared(*room);
    const Json& a = f["args"];
    std::uint64_t entity = 0;
    if (auto it = a.find("id"); it != a.end() && it->is_number_unsigned()) entity = it->get<std::uint64_t>();
    std::string error;
    Json value = nullptr;
    if (*op == "get") {
      value = shared.settings(Clock::now());
    } else if (*op == "set") {
      error = shared.set(a, Clock::now());
    } else if (*op == "entity.create") {
      error = shared.create(a, entity);
      if (error.empty()) value = {{"id", entity}};
    } else if (*op == "entity.update") {
      error = a.contains("patch") ? shared.update(entity, a["patch"]) : "invalid_entity";
    } else if (*op == "entity.delete") {
      error = shared.remove(entity);
    } else if (*op == "entity.damage") {
      const bool amount = a.contains("amount") && a["amount"].is_number_integer() && a["amount"] >= 1 && a["amount"] <= 10000;
      error = amount ? shared.damage(entity, a["amount"].get<int>(), "", nullptr) : "invalid_damage";
    } else if (*op == "entity.get") {
      auto it = shared.entities().find(entity);
      if (it == shared.entities().end()) error = "unknown_entity";
      else value = it->second.full();
    } else if (*op == "entity.list") {
      value = Json::array();
      for (const auto& [key, _] : shared.entities()) value.push_back(key);
    } else if (*op == "clear_area") {
      const auto kinds = a.find("kinds");
      bool ok = kinds != a.end() && kinds->is_array() && !kinds->empty() && kinds->size() <= 2 &&
          std::all_of(kinds->begin(), kinds->end(), [](const Json& k) { return k == "vehicles" || k == "pedestrians"; });
      for (const char* k : {"x", "y", "z", "radius"}) ok = ok && a.contains(k) && a[k].is_number();
      ok = ok && a["radius"] >= 1 && a["radius"] <= 1000 &&
          valid_pose({a["x"].get<double>(), a["y"].get<double>(), a["z"].get<double>(), 0, {}, {}, {}});
      if (!ok) error = "invalid_area";
      else value = world_.broadcast_v8(*room, {{"type", "area_clear"}, {"tick", world_.tick()},
          {"position", {{"x", a["x"]}, {"y", a["y"]}, {"z", a["z"]}}}, {"radius", a["radius"]}, {"kinds", *kinds}});
    } else {
      error = "unknown_op";
    }
    reply(id, error.empty(), error, value);
  }
  void storage(std::uint64_t id, const Json& f, bool put) {
    const auto scope = str(f, "scope"), key = str(f, "key");
    if (!scope || !key || (put && (!f.contains("value") || !f.contains("revision") || !f["revision"].is_number_unsigned())))
      return reply(id, false, "invalid_storage");
    auto self = shared_from_this();
    boost::asio::post(workers_, [self, generation = generation_, id, put, scope = *scope, key = *key,
                                 value = put ? f["value"] : Json(nullptr),
                                 revision = put ? f["revision"].get<std::int64_t>() : 0] {
      Json out = nullptr;
      std::string error;
      try {
        if (!put) {
          if (auto v = self->storage_.gamemode_get("csharp-host", scope, key))
            out = {{"revision", v->revision}, {"value", v->value}};
        } else if (auto r = self->storage_.gamemode_put("csharp-host", scope, key, value, revision)) {
          out = {{"revision", *r}};
        } else {
          error = "conflict";
        }
      } catch (const std::invalid_argument&) {
        error = "invalid_storage";
      } catch (const std::exception& e) {
        error = "storage_error";
        std::cerr << std::string("gamemode storage failed: ") + e.what() + "\n";
      }
      boost::asio::post(self->io_, [self, generation, id, error, out = std::move(out)] {
        if (generation == self->generation_) self->reply(id, error.empty(), error, out);
      });
    });
  }

  boost::asio::io_context& io_;
  boost::asio::thread_pool& workers_;
  World& world_;
  Storage& storage_;
  std::vector<std::string> argv_;
  std::chrono::milliseconds command_timeout_;
  boost::asio::steady_timer timer_;
  std::unique_ptr<scripting::HostProcess> process_;
  std::map<std::uint64_t, Admission> admissions_;
  Commands commands_;
  std::map<std::string, std::set<std::string>> capabilities_;
  std::uint64_t next_id_ = 0, generation_ = 0, polls_ = 0;
  bool up_ = false, stopping_ = false;
};
}  // namespace vita
