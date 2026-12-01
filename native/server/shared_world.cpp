#include "shared_world.hpp"

#include <algorithm>
#include <cmath>
#include <initializer_list>
#include <optional>

namespace vita {
namespace {
constexpr double max_xy = 20000, max_z = 5000;
constexpr std::int64_t max_id = (std::int64_t{1} << 53) - 1;

bool num(const Json& j, const char* key, double lo, double hi, double& out) {
  auto it = j.find(key);
  if (it == j.end() || !it->is_number()) return false;
  const auto v = it->get<double>();
  if (!std::isfinite(v) || v < lo || v > hi) return false;
  out = v;
  return true;
}
bool integer(const Json& j, const char* key, std::int64_t lo, std::int64_t hi, std::int64_t& out) {
  auto it = j.find(key);
  if (it == j.end() || !it->is_number_integer()) return false;
  if (it->is_number_unsigned() && it->get<std::uint64_t>() > static_cast<std::uint64_t>(hi)) return false;
  const auto v = it->get<std::int64_t>();
  if (v < lo || v > hi) return false;
  out = v;
  return true;
}
bool flag(const Json& j, const char* key, bool& out) {
  auto it = j.find(key);
  if (it == j.end() || !it->is_boolean()) return false;
  out = it->get<bool>();
  return true;
}
bool point(const Json& j, double& x, double& y, double& z) {
  return j.is_object() && j.size() == 3 && num(j, "x", -max_xy, max_xy, x) && num(j, "y", -max_xy, max_xy, y) &&
         num(j, "z", -max_z, max_z, z);
}
bool field_point(const Json& j, const char* key, double& x, double& y, double& z) {
  auto it = j.find(key);
  return it != j.end() && point(*it, x, y, z);
}
std::optional<std::string> str(const Json& j, const char* key) {
  auto it = j.find(key);
  return it != j.end() && it->is_string() ? std::optional(it->get<std::string>()) : std::nullopt;
}
bool keys(const Json& j, std::initializer_list<const char*> allowed) {
  if (!j.is_object()) return false;
  for (auto it = j.begin(); it != j.end(); ++it)
    if (std::none_of(allowed.begin(), allowed.end(), [&](const char* k) { return it.key() == k; })) return false;
  return true;
}
bool hex(const std::string& s, std::size_t size) {
  return s.size() == size && s.find_first_not_of("0123456789abcdef") == std::string::npos;
}
bool rotation(const Json& j, const char* key, double (&q)[4]) {
  auto it = j.find(key);
  if (it == j.end() || !it->is_array() || it->size() != 4) return false;
  double v[4], n = 0;
  for (std::size_t i = 0; i < 4; ++i) {
    if (!(*it)[i].is_number()) return false;
    v[i] = (*it)[i].get<double>();
    if (!std::isfinite(v[i])) return false;
    n += v[i] * v[i];
  }
  n = std::sqrt(n);
  if (std::abs(n - 1) > 0.05) return false;
  for (std::size_t i = 0; i < 4; ++i) q[i] = v[i] / n;
  return true;
}
// Headings are compass-like degrees, as in poses: 0 = +y, 90 = +x.
void heading(double degrees, double (&q)[4]) {
  const double half = -degrees * std::acos(-1.0) / 360.0;
  q[0] = q[1] = 0;
  q[2] = std::sin(half);
  q[3] = std::cos(half);
}
bool spec_list(const Json& j, std::vector<std::uint32_t>& out) {
  if (!j.is_array() || j.size() != 10) return false;
  for (const auto& h : j) {
    if (!h.is_number_integer() || h < 0 || h > 0xffffffffLL) return false;
    out.push_back(h.get<std::uint32_t>());
  }
  return true;
}
double planar(double ax, double ay, double bx, double by) { return std::hypot(ax - bx, ay - by); }

std::string check_setting(const std::string& key, const Json& v) {
  double d = 0, x = 0, y = 0, z = 0;
  bool b = false;
  std::int64_t n = 0;
  if (key == "time")
    return keys(v, {"seconds", "scale", "frozen"}) && num(v, "seconds", 0, 86399.999, d) && num(v, "scale", 0, 3600, d) &&
                   flag(v, "frozen", b) ? "" : "invalid_time";
  if (key == "weather")
    return keys(v, {"type", "transition_ms"}) && hex(str(v, "type").value_or(""), 8) &&
                   integer(v, "transition_ms", 0, 3600000, n) ? "" : "invalid_weather";
  if (key == "wind")
    return keys(v, {"speed", "direction"}) && num(v, "speed", 0, 100, d) && num(v, "direction", 0, 360, d) ? "" : "invalid_wind";
  if (key == "traffic")
    return keys(v, {"enabled", "density", "parked", "shared"}) && flag(v, "enabled", b) && num(v, "density", 0, 1, d) &&
                   num(v, "parked", 0, 1, d) && flag(v, "shared", b) ? "" : "invalid_traffic";
  if (key == "pedestrians")
    return keys(v, {"density", "scenario"}) && num(v, "density", 0, 1, d) && num(v, "scenario", 0, 1, d) ? "" : "invalid_pedestrians";
  if (key == "police") {
    const auto mode = v.is_object() ? str(v, "mode").value_or("") : "";
    return keys(v, {"mode", "max_level"}) && integer(v, "max_level", 0, 6, n) &&
                   (mode == "game" || mode == "off" || mode == "capped") ? "" : "invalid_police";
  }
  if (key == "combat") return keys(v, {"pvp"}) && flag(v, "pvp", b) ? "" : "invalid_combat";
  if (key == "hidden") {
    if (!v.is_array() || v.size() > max_hidden_objects) return "invalid_hidden";
    for (const auto& h : v)
      if (!keys(h, {"model", "position", "radius"}) || !valid_model(str(h, "model").value_or("")) ||
          !field_point(h, "position", x, y, z) || !num(h, "radius", 0.1, 100, d)) return "invalid_hidden";
    return "";
  }
  return "unknown_setting";
}
}  // namespace

bool valid_model(const std::string& model) { return hex(model, 16); }

std::string check_task(const Json& task, const std::string& kind) {
  const char* bad = "invalid_task";
  if (!task.is_object()) return bad;
  const auto type = str(task, "type").value_or("");
  double x = 0, y = 0, z = 0, d = 0;
  if (type == "stand") return task.size() == 1 ? "" : bad;
  if (kind == "npc") {
    if (type == "go_to")
      return task.size() == 3 && field_point(task, "to", x, y, z) && num(task, "speed", 0.5, 3, d) ? "" : bad;
    if (type == "heading") return task.size() == 2 && num(task, "degrees", -360, 360, d) ? "" : bad;
    if (type == "follow")
      return task.size() == 3 && str(task, "player").value_or("").size() == 36 && num(task, "speed", 0.5, 3, d) ? "" : bad;
    if (type == "flee")
      return task.size() == 3 && field_point(task, "from", x, y, z) && num(task, "speed", 0.5, 3, d) ? "" : bad;
  }
  if (kind == "vehicle" && type == "drive_wander") return task.size() == 2 && num(task, "speed", 1, 60, d) ? "" : bad;
  return bad;
}

Json Entity::full() const {
  Json j = state();
  j["kind"] = kind;
  j["model"] = model.empty() ? Json(nullptr) : Json(model);
  j["revision"] = revision;
  j["owner"] = owner.empty() ? Json(nullptr) : Json(owner);
  j["owner_epoch"] = owner_epoch;
  j["health"] = health;
  j["max_health"] = max_health;
  j["dead"] = dead;
  j["visible"] = visible;
  j["collision"] = collision;
  j["frozen"] = frozen;
  j["invincible"] = invincible;
  j["ambient"] = ambient;
  j["task"] = task;
  j["task_id"] = task_id;
  j["spec"] = spec.empty() ? Json(nullptr) : Json(spec);
  return j;
}
Json Entity::state() const {
  return {{"id", id}, {"position", {{"x", x}, {"y", y}, {"z", z}}}, {"rotation", Json::array({q[0], q[1], q[2], q[3]})},
          {"velocity", {{"x", vx}, {"y", vy}, {"z", vz}}}};
}

void SharedRoom::emit(const char* event, const Entity& e, std::string player, int amount) {
  if (events_.size() < 1024) events_.push_back({name_, event, std::move(player), e.id, e.task_id, amount});
}

std::string SharedRoom::set(const Json& patch, Clock::time_point now) {
  if (!patch.is_object() || patch.empty()) return "invalid_settings";
  static const std::set<std::string> known = {"time", "weather", "wind", "traffic", "pedestrians", "police", "hidden", "combat"};
  for (auto it = patch.begin(); it != patch.end(); ++it) {
    if (it->is_null()) {
      if (!known.count(it.key())) return "unknown_setting";
    } else if (auto error = check_setting(it.key(), *it); !error.empty()) {
      return error;
    }
  }
  for (auto it = patch.begin(); it != patch.end(); ++it) {
    if (it->is_null()) settings_.erase(it.key());
    else settings_[it.key()] = *it;
    if (it.key() == "time") time_at_ = now;
    if (it.key() == "weather") weather_at_ = now;
  }
  ++revision_;
  return "";
}
Json SharedRoom::settings(Clock::time_point now) const {
  Json out = settings_;
  for (const char* key : {"time", "weather", "wind", "traffic", "pedestrians", "police", "hidden", "combat"})
    if (!out.contains(key)) out[key] = nullptr;
  if (auto& t = out["time"]; !t.is_null() && !t["frozen"].get<bool>()) {
    const double elapsed = std::chrono::duration<double>(now - time_at_).count();
    t["seconds"] = std::fmod(t["seconds"].get<double>() + elapsed * t["scale"].get<double>(), 86400.0);
  }
  if (auto& w = out["weather"]; !w.is_null()) {
    const auto elapsed = std::chrono::duration_cast<std::chrono::milliseconds>(now - weather_at_).count();
    w["elapsed_ms"] = std::clamp<std::int64_t>(elapsed, 0, w["transition_ms"].get<std::int64_t>());
  }
  return out;
}
bool SharedRoom::shares_traffic() const {
  auto it = settings_.find("traffic");
  return it != settings_.end() && (*it)["shared"].get<bool>() && (*it)["enabled"].get<bool>();
}

bool SharedRoom::allows_pvp() const {
  auto it = settings_.find("combat");
  return it != settings_.end() && (*it)["pvp"].get<bool>();
}

std::string SharedRoom::create(const Json& a, std::uint64_t& id) {
  if (!keys(a, {"kind", "model", "position", "heading", "rotation", "health", "visible", "collision", "frozen",
                "invincible", "reaction", "task", "spec"})) return "invalid_entity";
  if (entities_.size() >= max_room_entities) return "limit";
  Entity e;
  e.kind = str(a, "kind").value_or("");
  if (e.kind != "npc" && e.kind != "vehicle" && e.kind != "object") return "invalid_entity";
  if (a.contains("model") && !a["model"].is_null()) {
    e.model = str(a, "model").value_or("");
    if (!valid_model(e.model)) return "invalid_model";
  } else if (e.kind != "npc") {
    return "invalid_model";
  }
  if (!field_point(a, "position", e.x, e.y, e.z)) return "invalid_position";
  if (e.kind == "object") e.frozen = true;
  if (e.kind == "vehicle") e.health = e.max_health = 1000;
  if (a.contains("spec") && !a["spec"].is_null() && (e.kind != "vehicle" || !spec_list(a["spec"], e.spec))) return "invalid_entity";
  e.id = next_id_ + 1;
  Json patch = a;
  for (const char* key : {"kind", "model", "position", "spec"}) patch.erase(key);
  entities_[e.id] = e;
  if (!patch.empty()) {
    if (auto error = update(e.id, patch); !error.empty()) {
      entities_.erase(e.id);
      return error;
    }
  }
  id = ++next_id_;
  auto& made = entities_[id];
  if (a.contains("health")) made.max_health = std::max(1, made.health);
  emit("created", made);
  return "";
}
std::string SharedRoom::update(std::uint64_t id, const Json& patch) {
  auto it = entities_.find(id);
  if (it == entities_.end()) return "unknown_entity";
  if (!keys(patch, {"position", "heading", "rotation", "health", "visible", "collision", "frozen", "invincible", "reaction",
                    "task"}) || patch.empty()) return "invalid_entity";
  Entity e = it->second;
  double d = 0;
  std::int64_t n = 0;
  const auto has = [&](const char* k) { return patch.contains(k); };
  if (has("position") && !point(patch["position"], e.x, e.y, e.z)) return "invalid_position";
  if (has("heading")) {
    if (has("rotation") || !num(patch, "heading", -360, 360, d)) return "invalid_rotation";
    heading(d, e.q);
  }
  if (has("rotation") && !rotation(patch, "rotation", e.q)) return "invalid_rotation";
  if (has("health")) {
    if (e.kind == "object" || !integer(patch, "health", 0, 100000, n)) return "invalid_health";
    e.health = static_cast<int>(n);
    e.max_health = std::max(e.max_health, e.health);
    e.dead = e.health == 0;
  }
  if ((has("visible") && !flag(patch, "visible", e.visible)) || (has("collision") && !flag(patch, "collision", e.collision)) ||
      (has("frozen") && !flag(patch, "frozen", e.frozen)) || (has("invincible") && !flag(patch, "invincible", e.invincible)))
    return "invalid_entity";
  if (has("reaction")) {
    e.reaction = str(patch, "reaction").value_or("");
    if (e.reaction != "none" && e.reaction != "flee") return "invalid_entity";
  }
  if (has("task")) {
    if (auto error = check_task(patch["task"], e.kind); !error.empty()) return error;
    e.task = patch["task"];
    ++e.task_id;
  }
  if (has("position") || has("heading") || has("rotation")) {
    e.vx = e.vy = e.vz = 0;
    ++e.state_seq;
    ++e.owner_epoch;  // states the owner sent before the move are stale
  }
  ++e.revision;
  const bool died = e.dead && !it->second.dead;
  if (died && !has("task")) {  // as in damage(): the dead do nothing
    e.task = {{"type", "stand"}};
    ++e.task_id;
  }
  it->second = std::move(e);
  if (died) emit("died", it->second);
  return "";
}
std::string SharedRoom::remove(std::uint64_t id) {
  auto it = entities_.find(id);
  if (it == entities_.end()) return "unknown_entity";
  emit("deleted", it->second);
  entities_.erase(it);
  return "";
}
std::string SharedRoom::damage(std::uint64_t id, int amount, const std::string& attacker, const SharedPlayer* from) {
  auto it = entities_.find(id);
  if (it == entities_.end()) return "unknown_entity";
  auto& e = it->second;
  if (amount < 1 || amount > 10000) return "invalid_damage";
  if (from && std::hypot(from->x - e.x, from->y - e.y, from->z - e.z) > damage_radius) return "too_far";
  if (e.kind == "object" || e.dead || e.invincible) return "";
  e.health = std::max(0, e.health - amount);
  ++e.revision;
  emit("damaged", e, attacker, amount);
  if (e.health == 0) {
    e.dead = true;
    e.task = {{"type", "stand"}};
    ++e.task_id;
    emit("died", e, attacker, amount);
  } else if (e.reaction == "flee" && e.kind == "npc") {
    const Json away = from ? Json{{"x", from->x}, {"y", from->y}, {"z", from->z}} : Json{{"x", e.x}, {"y", e.y}, {"z", e.z}};
    e.task = {{"type", "flee"}, {"from", away}, {"speed", 2.0}};
    ++e.task_id;
  }
  return "";
}
std::string SharedRoom::owner_state(const std::string& player, const Json& s) {
  std::int64_t id = 0, epoch = 0, done = 0;
  double x = 0, y = 0, z = 0, q[4], vx = 0, vy = 0, vz = 0;
  const bool task = s.is_object() && s.contains("task_done");
  if (!keys(s, {"id", "epoch", "position", "rotation", "velocity", "task_done"}) || s.size() != (task ? 6u : 5u) ||
      !integer(s, "id", 1, max_id, id) || !integer(s, "epoch", 0, UINT32_MAX, epoch) || !field_point(s, "position", x, y, z) ||
      !rotation(s, "rotation", q) || !s.contains("velocity") || !keys(s["velocity"], {"x", "y", "z"}) ||
      !num(s["velocity"], "x", -500, 500, vx) || !num(s["velocity"], "y", -500, 500, vy) ||
      !num(s["velocity"], "z", -500, 500, vz) || (task && !integer(s, "task_done", 1, max_id, done))) return "invalid_message";
  auto it = entities_.find(static_cast<std::uint64_t>(id));
  if (it == entities_.end() || it->second.owner != player || it->second.owner_epoch != static_cast<std::uint32_t>(epoch)) return "";
  auto& e = it->second;
  e.x = x, e.y = y, e.z = z, e.vx = vx, e.vy = vy, e.vz = vz;
  std::copy(q, q + 4, e.q);
  ++e.state_seq;
  if (task && static_cast<std::uint64_t>(done) == e.task_id && e.task["type"] != "stand") {
    emit("task_done", e, player);
    e.task = {{"type", "stand"}};
    ++e.task_id;
    ++e.revision;
  }
  return "";
}
std::string SharedRoom::offer(const std::string& player, const Json& m, Json& ack) {
  ack = {{"type", "ambient_ack"}, {"ids", Json::object()}};
  if (!m["add"].is_array() || !m["remove"].is_array() || m["add"].size() > 16 || m["remove"].size() > 32) return "invalid_message";
  std::vector<std::pair<std::string, Entity>> fresh;
  for (const auto& a : m["add"]) {
    Entity e;
    if (!keys(a, {"key", "model", "position", "rotation", "spec"})) return "invalid_message";
    const auto key = str(a, "key").value_or("");
    e.model = str(a, "model").value_or("");
    if (key.empty() || key.size() > 24 || !valid_model(e.model) || !field_point(a, "position", e.x, e.y, e.z) ||
        !rotation(a, "rotation", e.q) || (a.contains("spec") && !a["spec"].is_null() && !spec_list(a["spec"], e.spec)))
      return "invalid_message";
    e.kind = "vehicle";
    e.ambient = true;
    e.health = e.max_health = 1000;
    e.task = {{"type", "drive_wander"}, {"speed", 12.0}};
    fresh.emplace_back(key, std::move(e));
  }
  for (const auto& r : m["remove"])
    if (!r.is_number_unsigned()) return "invalid_message";
  // Removal stays allowed after losing the role: the car left the owner's game.
  for (const auto& r : m["remove"]) {
    auto it = entities_.find(r.get<std::uint64_t>());
    if (it != entities_.end() && it->second.ambient && it->second.owner == player) remove(it->first);
  }
  if (!shares_traffic() || !ambient_host(player)) return "";
  auto mine = static_cast<std::size_t>(std::count_if(entities_.begin(), entities_.end(),
      [&](const auto& p) { return p.second.ambient && p.second.owner == player; }));
  for (auto& [key, e] : fresh) {
    if (mine >= max_ambient_per_host || entities_.size() >= max_room_entities) break;
    e.id = ++next_id_;
    e.owner = player;
    e.owner_epoch = 1;
    ack["ids"][key] = e.id;
    ++mine;
    entities_[e.id] = std::move(e);
  }
  return "";
}

void SharedRoom::set_owner(Entity& e, const std::string& owner) {
  if (e.owner == owner) return;
  e.owner = owner;
  ++e.owner_epoch;
  ++e.revision;
  emit("owner_changed", e, owner);
}
void SharedRoom::assign(const std::vector<SharedPlayer>& players) {
  std::map<std::string, const SharedPlayer*> able;
  for (const auto& p : players)
    if (p.can_own) able[p.id] = &p;
  for (auto it = entities_.begin(); it != entities_.end();) {
    auto& e = it->second;
    if (e.kind == "object") { ++it; continue; }  // static: nobody simulates it
    const SharedPlayer* best = nullptr;
    double best_d = owner_radius;
    for (const auto& [id, p] : able) {
      const double d = planar(p->x, p->y, e.x, e.y);
      if (d < best_d) best = p, best_d = d;
    }
    auto current = able.find(e.owner);
    if (current != able.end()) {
      const double d = planar(current->second->x, current->second->y, e.x, e.y);
      // Hand over only to someone clearly closer, so ownership does not bounce.
      const bool closer = best && best->id != e.owner && best_d < d * 0.6 && d - best_d > 30;
      if (d <= owner_release_radius && !closer) { ++it; continue; }
    }
    if (!best && e.ambient) {  // nobody near: ambient traffic just ends
      emit("deleted", e);
      it = entities_.erase(it);
      continue;
    }
    set_owner(e, best ? best->id : "");
    ++it;
  }
  // Ambient hosts: one simulator per group of nearby players; the current host
  // keeps the role while it is near, otherwise the lowest id takes it.
  std::set<std::string> hosts;
  auto near_host = [&](const SharedPlayer& p, double radius) {
    std::string found;
    double best = radius;
    for (const auto& h : hosts) {
      const double d = planar(able[h]->x, able[h]->y, p.x, p.y);
      if (d < best) best = d, found = h;
    }
    return found;
  };
  for (const auto& h : hosts_)
    if (able.count(h) && near_host(*able[h], owner_radius).empty()) hosts.insert(h);
  for (const auto& [id, p] : able)
    if (!hosts.count(id) && near_host(*p, owner_release_radius).empty()) hosts.insert(id);
  std::map<std::string, std::string> host_of;
  for (const auto& [id, p] : able) host_of[id] = hosts.count(id) ? id : near_host(*p, owner_release_radius);
  if (hosts != hosts_ || host_of != host_of_) {
    hosts_ = std::move(hosts);
    host_of_ = std::move(host_of);
    if (shares_traffic()) ++revision_;
  }
}
std::string SharedRoom::host_of(const std::string& player) const {
  auto it = host_of_.find(player);
  return it == host_of_.end() ? "" : it->second;
}
void SharedRoom::forget(const std::string& player) {
  known_.erase(player);
  hosts_.erase(player);
  host_of_.erase(player);
  for (auto& [_, e] : entities_)
    if (e.owner == player) set_owner(e, "");
}

std::vector<Json> SharedRoom::stream(const SharedPlayer& p, std::uint64_t tick, bool states) {
  auto& known = known_[p.id];
  std::vector<Json> out;
  Json upsert = Json::array(), state = Json::array(), remove = Json::array();
  auto flush = [&] {
    if (upsert.empty() && state.empty() && remove.empty()) return;
    out.push_back({{"type", "entities"}, {"tick", tick}, {"upsert", upsert}, {"state", state}, {"remove", remove}});
    upsert = state = remove = Json::array();
  };
  for (auto it = known.begin(); it != known.end();) {
    auto e = entities_.find(it->first);
    if (e != entities_.end() && (e->second.owner == p.id || planar(p.x, p.y, e->second.x, e->second.y) <= entity_leave_radius)) {
      ++it;
      continue;
    }
    remove.push_back(it->first);
    it = known.erase(it);
  }
  for (auto& [id, e] : entities_) {
    auto it = known.find(id);
    if (it == known.end()) {
      if (e.owner != p.id && planar(p.x, p.y, e.x, e.y) > entity_enter_radius) continue;
      it = known.emplace(id, Known{}).first;
    }
    auto& k = it->second;
    if (k.revision != e.revision) {
      upsert.push_back(e.full());
      k.revision = e.revision;
      k.state_seq = e.state_seq;
    } else if (states && k.state_seq != e.state_seq) {
      k.state_seq = e.state_seq;
      if (e.owner != p.id) state.push_back(e.state());
    }
    if (upsert.size() + state.size() >= 32) flush();
  }
  flush();
  return out;
}
}  // namespace vita
