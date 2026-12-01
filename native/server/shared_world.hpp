#pragma once
// Server-owned world of a room (protocol v8): shared clock, weather, wind,
// ambient density, police policy, hidden map objects and server entities
// (NPCs, vehicles, objects) with one simulating owner each. Engine independent:
// clients apply the state; the server cannot verify that their game did.
#include <nlohmann/json.hpp>

#include <chrono>
#include <cstdint>
#include <map>
#include <set>
#include <string>
#include <utility>
#include <vector>

namespace vita {
using Json = nlohmann::json;
using Clock = std::chrono::steady_clock;

constexpr std::size_t max_room_entities = 256, max_hidden_objects = 64, max_ambient_per_host = 32;
// Enter/leave radii differ so an entity at the border does not flicker.
constexpr double entity_enter_radius = 400, entity_leave_radius = 450;
constexpr double owner_radius = 300, owner_release_radius = 350;
constexpr double damage_radius = 300;
constexpr int max_damage_per_second = 1000;  // what one client may deal to other players

struct SharedPlayer {  // what a room needs to know about a v8 player
  std::string id;
  double x = 0, y = 0, z = 0;
  bool can_own = false;  // announced the "entity.sync" capability
};

struct Entity {
  std::uint64_t id = 0;
  std::string kind, model;  // npc | vehicle | object; 16 hex digits, or "" for the client's own model (npc)
  std::vector<std::uint32_t> spec;
  double x = 0, y = 0, z = 0, q[4] = {0, 0, 0, 1};
  double vx = 0, vy = 0, vz = 0;
  int health = 200, max_health = 200;
  bool dead = false, visible = true, collision = true, frozen = false, invincible = false;
  bool ambient = false;           // came from a client's own traffic
  std::string reaction = "none";  // none | flee: the same task on every client
  Json task = {{"type", "stand"}};
  std::uint64_t task_id = 1;
  std::string owner;
  std::uint32_t owner_epoch = 0;
  std::uint64_t revision = 1, state_seq = 0;  // revision: settings; state_seq: position stream
  Json full() const;
  Json state() const;
};

struct EntityEvent {
  std::string room, event, player;  // created | deleted | died | damaged | task_done | owner_changed
  std::uint64_t entity = 0, task_id = 0;
  int amount = 0;
};

class SharedRoom {
 public:
  explicit SharedRoom(std::string name) : name_(std::move(name)) {}

  // Settings: a partial object; null returns that key to the game's control.
  // Returns an error code, or "" and increases revision().
  std::string set(const Json& patch, Clock::time_point now);
  Json settings(Clock::time_point now) const;
  std::uint64_t revision() const { return revision_; }
  bool shares_traffic() const;
  bool allows_pvp() const;

  std::string create(const Json& args, std::uint64_t& id);
  std::string update(std::uint64_t id, const Json& patch);
  std::string remove(std::uint64_t id);
  std::string damage(std::uint64_t id, int amount, const std::string& attacker, const SharedPlayer* from);
  // Streamed by the owner. Stale epochs are ignored (the owner changed meanwhile).
  std::string owner_state(const std::string& player, const Json& state);
  // Traffic of the ambient host: creates/forgets the ambient vehicles it simulates.
  std::string offer(const std::string& player, const Json& message, Json& ack);

  // Reassigns owners and ambient hosts. Call a few times per second.
  void assign(const std::vector<SharedPlayer>& players);
  bool ambient_host(const std::string& player) const { return hosts_.count(player) != 0; }
  std::string host_of(const std::string& player) const;
  void forget(const std::string& player);

  // Entity messages for one player since the last call (the position stream
  // only when `states`).
  std::vector<Json> stream(const SharedPlayer& player, std::uint64_t tick, bool states);
  const std::map<std::uint64_t, Entity>& entities() const { return entities_; }
  std::vector<EntityEvent> take_events() { return std::exchange(events_, {}); }

 private:
  struct Known { std::uint64_t revision = 0, state_seq = 0; };
  void emit(const char* event, const Entity& e, std::string player = {}, int amount = 0);
  void set_owner(Entity& e, const std::string& owner);
  std::string name_;
  Json settings_ = Json::object();
  Clock::time_point time_at_{}, weather_at_{};
  std::uint64_t revision_ = 0, next_id_ = 0;
  std::map<std::uint64_t, Entity> entities_;
  std::map<std::string, std::map<std::uint64_t, Known>> known_;
  std::map<std::string, std::string> host_of_;
  std::set<std::string> hosts_;
  std::vector<EntityEvent> events_;
};

bool valid_model(const std::string& model);
std::string check_task(const Json& task, const std::string& kind);
}  // namespace vita
