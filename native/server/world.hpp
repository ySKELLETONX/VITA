#pragma once

#include "authority.hpp"
#include "shared_world.hpp"

#include <nlohmann/json.hpp>
#include <array>
#include <chrono>
#include <cstdint>
#include <deque>
#include <map>
#include <memory>
#include <optional>
#include <set>
#include <string>
#include <vector>

namespace vita {
constexpr uint64_t max_seq = (uint64_t{1} << 53) - 1;
constexpr size_t max_players = 256, room_capacity = 32, event_backlog = 256;

// The scripting host may install this on the I/O thread before serving clients.
// Callbacks run on that thread and must return promptly; no engine coordinates
// are implied by simulation positions. Exceptions are contained by World.
struct WorldEvent {
  enum class Kind { joined, left, respawn } kind;
  std::string room, player_id, name, reason;
  uint64_t tick = 0, respawn_seq = 0;
  uint32_t spawn_epoch = 0;
};
struct EventSink {
  virtual ~EventSink() = default;
  virtual void on_world_event(const WorldEvent&) = 0;
  // Implausible reported pose (at most one per player per second).
  virtual void on_pose_violation(const std::string&, const std::string&, double, double, bool) {}
  // Something happened to a server entity (protocol v8).
  virtual void on_entity_event(const EntityEvent&) {}
  virtual void on_player_damage(const std::string& /*room*/, const std::string& /*from*/, const std::string& /*to*/, int) {}
};

// Engine-space pose (protocol v5): position and heading observed by the
// player's own game bridge, relayed to peers. The server bounds-checks it but
// cannot verify it against the game; respawn overrides it with the configured
// engine airport point.
// Vehicle the player reports being in (protocol v7). `model` is the game's 64-bit
// model hash as 16 lowercase hex digits; `driver` is the peer driving it, when a
// passenger rides with another player; forward/up are unit vectors.
struct VehiclePose {
  std::string model;
  std::vector<std::uint32_t> spec = {};  // appearance hashes: empty or vehicle_spec_size
  int seat = 0;
  std::optional<std::string> driver = {};
  double x = 0, y = 0, z = 0, fx = 0, fy = 1, fz = 0, ux = 0, uy = 0, uz = 1;
};
struct EnginePose {
  double x = 0, y = 0, z = 0, heading = 0;
  std::optional<VehiclePose> vehicle = {};
  std::optional<std::array<double, 3>> fire = {};  // v8: point being shot at, while shooting
  std::string weapon = {};  // v8: hash of the weapon in hand, 8 hex digits, or empty
};
constexpr double max_vehicle_offset = 30, max_fire_distance = 300;
constexpr std::size_t vehicle_spec_size = 10;
constexpr double max_engine_xy = 20000, max_engine_z = 5000;

struct Player {
  std::string id, room, name, name_key;
  float x = 0, y = 0, dx = 0, dy = 0;
  uint64_t ack_seq = 0, received_seq = 0, respawn_seq = 0, pose_seq = 0;
  uint32_t spawn_epoch = 1, version = 4;
  Clock::time_point last_input = Clock::now();
  bool active = false, backlog_exceeded = false;
  std::optional<EnginePose> pose;
  PoseAuthority<EnginePose> authority;
  Clock::time_point last_violation{}, damage_window{};
  int damage_sent = 0;                           // v8: damage reported in the current second
  bool kicked = false, identified = false;  // identified: proved to own the nickname
  bool can_own = false;                          // v8: announced "entity.sync"
  std::uint64_t world_seen = ~std::uint64_t{0};  // v8: last SharedRoom revision sent
  std::deque<Json> events;
  // `far`: outside the viewer's stream radius (v8), so the engine pose is withheld.
  Json state(uint32_t peer_version = 4, bool far = false) const;
};

class World {
 public:
  void set_event_sink(std::shared_ptr<EventSink> sink) { sink_ = std::move(sink); }
  std::optional<std::string> reserve(const std::string& room, const std::string& name, std::string& error);
  std::string reserve(const std::string& room, const std::string& name, std::string& id, int);
  std::string activate(const std::string& id);
  std::string input(const std::string& id, uint64_t seq, float x, float y);
  std::string respawn(const std::string& id, uint64_t seq);
  // Protocol v5: engine pose from the player's bridge; own monotonic sequence.
  std::string pose(const std::string& id, uint64_t seq, const EnginePose& pose);
  void set_version(const std::string& id, uint32_t version);
  // Called on the I/O thread after a trusted gamemode callback completes.
  // A recipient must still be active in the event's room and speak v6.
  bool gamemode_message(const std::string& room, const std::string& id, const std::string& text);
  // For the trusted script host. push() needs an active player in `room` that
  // speaks at least `min_version`; kick() ends the session with "kicked".
  bool push(const std::string& room, const std::string& id, uint32_t min_version, Json message);
  bool kick(const std::string& id);
  void grant_move(const std::string& id, const EnginePose& target);
  void set_pose_policy(PosePolicy policy, double max_speed) { pose_policy_ = policy; max_speed_ = max_speed; }
  PosePolicy pose_policy() const { return pose_policy_; }
  const std::map<std::string, Player>& players() const { return players_; }
  // Server-configured engine airport; when set, respawn places the pose there.
  void set_engine_airport(std::optional<EnginePose> point) { engine_airport_ = point; }
  const std::optional<EnginePose>& engine_airport() const { return engine_airport_; }
  std::string command(const std::string& id,uint64_t seq,bool is_respawn,float x=0,float y=0) {
    return is_respawn ? respawn(id,seq) : input(id,seq,x,y);
  }
  std::optional<Player> remove(const std::string& id, const std::string& reason);
  void step();
  std::vector<Json> outbound(const std::string& id, std::string& error);
  size_t size() const { return players_.size(); }
  size_t rooms() const;
  std::pair<size_t,size_t> counts() const { return {size(),rooms()}; }
  size_t visible_in_room(const std::string& room) const;
  // Player already using this nickname (any room), reserved or active.
  std::vector<std::string> find_names(const std::string& key) const;
  uint64_t tick() const { return tick_; }
  // Protocol v8. The room's shared world; created from the defaults on first use.
  SharedRoom& shared(const std::string& room);
  const std::map<std::string, SharedRoom>& shared_rooms() const { return shared_; }
  // A trusted script owns this room's state: it survives an empty room.
  bool pin_shared(const std::string& room);
  // Settings every room starts with, by room name ("" = any other room).
  std::string set_room_defaults(const std::string& room, const Json& settings);
  void set_stream_radius(double radius) { stream_radius_ = radius; }
  double stream_radius() const { return stream_radius_; }
  void set_can_own(const std::string& id, bool value);
  void set_identified(const std::string& id);
  std::string entity_state(const std::string& id, const Json& states);
  std::string entity_damage(const std::string& id, std::uint64_t entity, int amount);
  std::string ambient(const std::string& id, const Json& message);
  // A shot that hit another player's copy in the sender's game. Relayed to the
  // victim, whose own game applies it, only where the room allows it.
  std::string player_damage(const std::string& id, const std::string& target, int amount);
  // Sends one message to every v8 player of the room; returns how many.
  std::size_t broadcast_v8(const std::string& room, const Json& message);
 private:
  void broadcast(const std::string& room, const std::string& subject, const Json& event);
  void emit(WorldEvent event);
  bool check_pose(Player& player, const EnginePose& pose);
  void drain_entity_events(SharedRoom& room);
  std::map<std::string, Player> players_;
  std::optional<EnginePose> engine_airport_;
  PosePolicy pose_policy_ = PosePolicy::off;
  double max_speed_ = 120;
  uint64_t tick_ = 0;
  double stream_radius_ = 0;  // 0: no limit
  std::map<std::string, SharedRoom> shared_;
  std::set<std::string> pinned_;
  std::map<std::string, Json> room_defaults_;
  std::shared_ptr<EventSink> sink_;
};

std::string uuid_v4();
bool valid_room(const std::string& room);
bool valid_name(const std::string& name);
bool valid_pose(const EnginePose& pose);
bool valid_vehicle(const EnginePose& pose);
Json pose_json(const EnginePose& pose);
}
