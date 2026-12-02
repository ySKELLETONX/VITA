#include "roster.hpp"

#include <algorithm>
#include <set>

namespace vita::client {
namespace {
bool u64(const Json& j, const char* key, std::uint64_t& out) {
  if (!j.contains(key)) return false;
  const auto& v = j[key];
  // Parsed text yields unsigned; values built in C++ from int are signed.
  if (v.is_number_unsigned()) { out = v.get<std::uint64_t>(); return true; }
  if (v.is_number_integer() && v.get<std::int64_t>() >= 0) { out = static_cast<std::uint64_t>(v.get<std::int64_t>()); return true; }
  return false;
}
bool text(const Json& j, const char* key, std::string& out) {
  if (!j.contains(key) || !j[key].is_string()) return false;
  out = j[key].get<std::string>();
  return true;
}
bool message_text(const std::string& s) {
  if (s.empty() || s.size() > 256) return false;
  for (std::size_t i = 0; i < s.size();) {
    const auto c = static_cast<unsigned char>(s[i]);
    std::uint32_t cp = 0; std::size_t n = 0;
    if (c < 0x80) { cp = c; n = 1; }
    else if (c >= 0xc2 && c <= 0xdf) { cp = c & 31; n = 2; }
    else if (c >= 0xe0 && c <= 0xef) { cp = c & 15; n = 3; }
    else if (c >= 0xf0 && c <= 0xf4) { cp = c & 7; n = 4; }
    else return false;
    if (i + n > s.size()) return false;
    for (std::size_t j = 1; j < n; ++j) {
      const auto d = static_cast<unsigned char>(s[i+j]);
      if ((d & 0xc0) != 0x80) return false;
      cp = (cp << 6) | (d & 63);
    }
    if ((n == 3 && cp < 0x800) || (n == 4 && cp < 0x10000) || cp > 0x10ffff ||
        (cp >= 0xd800 && cp <= 0xdfff) || cp < 32 || (cp >= 0x7f && cp <= 0x9f)) return false;
    i += n;
  }
  return true;
}
bool point(const Json& j, double& x, double& y) {
  if (!j.is_object() || j.size() != 2 || !j.contains("x") || !j.contains("y") ||
      !j["x"].is_number() || !j["y"].is_number()) return false;
  x = j["x"].get<double>();
  y = j["y"].get<double>();
  return true;
}
bool engine_pose(const Json& j, EnginePose& e) {
  if (!j.is_object() || j.size() != 2 || !j.contains("position") || !j.contains("heading") ||
      !j["heading"].is_number()) return false;
  const auto& p = j["position"];
  if (!p.is_object() || p.size() != 3 || !p.contains("x") || !p.contains("y") || !p.contains("z") ||
      !p["x"].is_number() || !p["y"].is_number() || !p["z"].is_number()) return false;
  e = {p["x"].get<double>(), p["y"].get<double>(), p["z"].get<double>(), j["heading"].get<double>()};
  return true;
}
bool player_state(const Json& j, PlayerState& p, int version) {
  std::uint64_t epoch = 0;
  const std::size_t fields = version >= engine_protocol_version ? 7 : 6;
  if (version >= engine_protocol_version) {
    if (!j.is_object() || !j.contains("engine")) return false;
    const auto& e = j["engine"];
    if (!e.is_null()) {
      EnginePose pose;
      const bool vehicle = version >= command_protocol_version && e.is_object() && e.contains("vehicle");
      const bool weapon = version >= world_protocol_version && e.is_object() && e.contains("weapon");
      const bool fire = version >= world_protocol_version && e.is_object() && e.contains("fire");
      if (!e.is_object() || e.size() != 2u + vehicle + weapon + fire || !u64(e, "pose_seq", p.pose_seq) || !e.contains("pose") ||
          !engine_pose(e["pose"], pose)) return false;
      p.engine = pose;
    }
  }
  if (!j.is_object() || j.size() != fields || !text(j, "id", p.id) || !text(j, "name", p.name) ||
      !u64(j, "ack_seq", p.ack_seq) || !u64(j, "respawn_seq", p.respawn_seq) ||
      !u64(j, "spawn_epoch", epoch) || epoch == 0 || epoch > UINT32_MAX ||
      !j.contains("simulation") || !j["simulation"].is_object() || j["simulation"].size() != 1 ||
      !j["simulation"].contains("position") || !point(j["simulation"]["position"], p.x, p.y))
    return false;
  p.spawn_epoch = static_cast<std::uint32_t>(epoch);
  return true;
}
EntityChange make(EntityChange::Kind kind, const PlayerState& player = {}, bool local = false) {
  EntityChange c{kind, player, local, {}, {}, std::nullopt};
  return c;
}
RosterResult failure(RosterError error, std::string detail = {}) {
  RosterResult r;
  r.error = error;
  r.detail = std::move(detail);
  return r;
}
}  // namespace

bool Roster::advance(std::uint64_t tick, RosterResult& result) {
  if (tick < last_tick_) {
    result = failure(RosterError::stale_tick, std::to_string(tick));
    return false;
  }
  last_tick_ = tick;
  return true;
}

RosterResult Roster::apply(const Json& m) {
  std::string type;
  if (!m.is_object() || !text(m, "type", type)) return failure(RosterError::malformed, "type");
  if (type != "error" && type != "welcome" && type != "snapshot" && type != "player_joined" && type != "player_left" && type != "gamemode_message" && type != "game_command" &&
      type != "world" && type != "entities" && type != "area_clear" && type != "ambient_ack" && type != "player_damage")
    return failure(RosterError::malformed, type);
  if (type == "error") {
    std::string code;
    if (!text(m, "code", code)) return failure(RosterError::malformed, "code");
    return failure(RosterError::server_error, code);
  }
  if (type == "welcome") {
    std::uint64_t version = 0, tick_hz = 0, ready_ms = 0;
    std::string id, room;
    if (!u64(m, "version", version)) return failure(RosterError::malformed, "version");
    if (version != protocol_version && version != engine_protocol_version && version != message_protocol_version &&
        version != command_protocol_version && version != world_protocol_version)
      return failure(RosterError::version_mismatch, std::to_string(version));
    if (local_) return failure(RosterError::duplicate_welcome);
    const auto& rp = m.value("respawn_point", Json());
    SpawnPoint spawn;
    if (!text(m, "player_id", id) || !text(m, "room", room) || !u64(m, "tick_hz", tick_hz) ||
        !u64(m, "ready_timeout_ms", ready_ms) || !rp.is_object() ||
        !text(rp, "destination", spawn.destination) || !text(rp, "coordinate_space", spawn.coordinate_space) ||
        !rp.contains("position") || !point(rp["position"], spawn.x, spawn.y) ||
        !rp.contains("engine_coordinates_verified") || !rp["engine_coordinates_verified"].is_boolean())
      return failure(RosterError::malformed, "welcome");
    spawn.engine_coordinates_verified = rp["engine_coordinates_verified"].get<bool>();
    if (version >= engine_protocol_version) {
      if (!m.contains("engine_respawn_point")) return failure(RosterError::malformed, "engine_respawn_point");
      const auto& erp = m["engine_respawn_point"];
      if (!erp.is_null()) {
        EnginePose pose;
        std::string destination, space;
        if (!erp.is_object() || erp.size() != 3 || !text(erp, "destination", destination) ||
            !text(erp, "coordinate_space", space) || space != "engine" || !erp.contains("pose") ||
            !engine_pose(erp["pose"], pose)) return failure(RosterError::malformed, "engine_respawn_point");
        spawn.engine = pose;
      }
      if (m.contains("story")) {
        const auto& story = m["story"];
        if (!story.is_string() || (story != "game" && story != "completed")) return failure(RosterError::malformed, "story");
        story_completed_ = story == "completed";
      }
    }
    version_ = static_cast<int>(version);
    local_ = id;
    spawn_ = spawn;
    return {};
  }
  if (!local_) return failure(RosterError::not_welcomed);
  std::uint64_t tick = 0;
  if (!u64(m, "tick", tick)) return failure(RosterError::malformed, "tick");
  RosterResult result;
  if (type == "gamemode_message") {
    std::string body;
    if (version_ < message_protocol_version || m.size() != 3 || !text(m, "text", body) || !message_text(body))
      return failure(RosterError::malformed, "gamemode_message");
    if (!advance(tick, result)) return result;
    result.messages.push_back(std::move(body));
    return result;
  }
  if (type == "game_command") {
    GameCommand c;
    if (version_ < command_protocol_version || m.size() != 5 || !u64(m, "id", c.id) || !text(m, "op", c.op) ||
        !m.contains("args") || !m["args"].is_object())
      return failure(RosterError::malformed, "game_command");
    if (!advance(tick, result)) return result;
    c.args = m["args"];
    result.commands.push_back(std::move(c));
    return result;
  }
  if (type == "world" || type == "entities" || type == "area_clear" || type == "ambient_ack" || type == "player_damage") {
    using Kind = WorldUpdate::Kind;
    const auto object = [&](const char* key) { return m.contains(key) && m[key].is_object(); };
    const auto array = [&](const char* key) { return m.contains(key) && m[key].is_array(); };
    std::uint64_t revision = 0;
    const bool ok = version_ >= world_protocol_version &&
        (type == "world" ? m.size() == 5 && u64(m, "revision", revision) && object("settings") && m.contains("ambient_host") &&
                               m["ambient_host"].is_boolean()
         : type == "entities" ? m.size() == 5 && array("upsert") && array("state") && array("remove")
         : type == "player_damage" ? m.size() == 4 && u64(m, "amount", revision) && m.contains("from") && m["from"].is_string()
         : type == "area_clear" ? m.size() == 5 && object("position") && m.contains("radius") && m["radius"].is_number() && array("kinds")
                                : m.size() == 3 && object("ids"));
    if (!ok) return failure(RosterError::malformed, type);
    if (!advance(tick, result)) return result;
    result.world.push_back({type == "world" ? Kind::settings : type == "entities" ? Kind::entities
                            : type == "area_clear" ? Kind::area_clear : type == "player_damage" ? Kind::player_damage : Kind::ambient_ack, m});
    return result;
  }
  if (type == "player_joined") {
    // Spawning waits for the snapshot, which carries full state.
    advance(tick, result);
    return result;
  }
  if (type == "player_left") {
    std::string id, reason;
    if (!text(m, "id", id) || !text(m, "reason", reason)) return failure(RosterError::malformed, "player_left");
    if (!advance(tick, result)) return result;
    // Unknown ids are expected right after joining; ignore them.
    if (known_.erase(id)) {
      auto c = make(EntityChange::Kind::despawn);
      c.id = id;
      c.reason = reason;
      result.changes.push_back(std::move(c));
    }
    return result;
  }
  if (type == "snapshot") {
    if (!m.contains("players") || !m["players"].is_array()) return failure(RosterError::malformed, "players");
    if (!advance(tick, result)) return result;
    return snapshot(m["players"], tick);
  }
  return failure(RosterError::malformed, type);
}

RosterResult Roster::snapshot(const Json& list, std::uint64_t) {
  std::vector<PlayerState> players;
  std::set<std::string> ids;
  for (const auto& item : list) {
    PlayerState p;
    if (!player_state(item, p, version_) || !ids.insert(p.id).second) return failure(RosterError::malformed, "player");
    players.push_back(std::move(p));
  }
  if (!ids.count(*local_)) return failure(RosterError::local_player_missing);
  for (const auto& p : players) {
    auto it = known_.find(p.id);
    if (it != known_.end() && p.spawn_epoch < it->second.spawn_epoch)
      return failure(RosterError::epoch_regressed, p.id);
  }
  RosterResult result;
  for (auto it = known_.begin(); it != known_.end();) {
    if (!ids.count(it->first)) {
      auto c = make(EntityChange::Kind::despawn);
      c.id = it->first;
      result.changes.push_back(std::move(c));
      it = known_.erase(it);
    } else {
      ++it;
    }
  }
  for (auto& p : players) {
    bool local = p.id == *local_;
    auto it = known_.find(p.id);
    if (it == known_.end()) {
      result.changes.push_back(make(EntityChange::Kind::spawn, p, local));
    } else if (p.spawn_epoch > it->second.spawn_epoch) {
      auto c = make(EntityChange::Kind::respawn, p, local);
      c.spawn = *spawn_;
      result.changes.push_back(std::move(c));
    } else if (!(it->second == p)) {
      result.changes.push_back(make(EntityChange::Kind::update, p, local));
    }
    known_[p.id] = std::move(p);
  }
  return result;
}
}  // namespace vita::client
