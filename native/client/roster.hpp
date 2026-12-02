#pragma once
// Engine-independent contract for the future C++ game client.
// Roster turns protocol v4 server messages into ordered EntityChange values; a
// real bridge only implements GameAdapter and feeds every received message
// through a Roster. Ported from the former Rust crate `vita-game-adapter`
// (archived in vita-rust-backup-20261127.tar.gz outside the repository).
#include <nlohmann/json.hpp>

#include <cstdint>
#include <map>
#include <optional>
#include <string>
#include <vector>

namespace vita::client {
using Json = nlohmann::json;
constexpr int protocol_version = 4;      // default join version
constexpr int engine_protocol_version = 5;  // adds engine pose relay
constexpr int message_protocol_version = 6; // adds targeted gamemode text
constexpr int command_protocol_version = 7; // adds game commands
constexpr int world_protocol_version = 8;   // adds the shared world

struct BuildIdentity {
  std::string executable_sha256;
  std::string target_family;
};

// v5: engine-space pose reported by a player's own bridge (game world units).
struct EnginePose {
  double x = 0, y = 0, z = 0, heading = 0;
  bool operator==(const EnginePose&) const = default;
};

struct PlayerState {
  std::string id, name;
  std::uint64_t ack_seq = 0, respawn_seq = 0, pose_seq = 0;
  std::uint32_t spawn_epoch = 1;
  double x = 0, y = 0;  // simulation space, not engine coordinates
  std::optional<EnginePose> engine;  // v5 only; nullopt until reported
  bool operator==(const PlayerState&) const = default;
};

struct SpawnPoint {
  std::string destination, coordinate_space;
  double x = 0, y = 0;
  bool engine_coordinates_verified = false;
  std::optional<EnginePose> engine;  // v5: operator-configured engine airport
};

struct EntityChange {
  enum class Kind {
    spawn,    // player entered the roster; local is the bridge's own player
    respawn,  // spawn_epoch increased: place discretely at spawn, never interpolate
    update,   // continuous state changed: interpolate
    despawn   // remove the entity
  } kind;
  PlayerState player;   // spawn/respawn/update
  bool local = false;   // spawn/respawn/update
  SpawnPoint spawn;     // respawn; if !engine_coordinates_verified the respawn
                        // must not be reported as done in the game world
  std::string id;       // despawn
  std::optional<std::string> reason;  // despawn; nullopt only if a snapshot
                                      // omitted a player without player_left
};

enum class RosterError {
  none, malformed, version_mismatch, duplicate_welcome, not_welcomed,
  stale_tick, local_player_missing, epoch_regressed, server_error
};

// v7: an operation requested by the server's gamemode. The bridge answers with
// {"type":"game_result","id":...,"ok":...,"error":"...","value":...} and must
// not report ok unless the engine call actually ran.
struct GameCommand {
  std::uint64_t id = 0;
  std::string op;
  Json args;
};

// v8: shared world of the room. `entities` carries full records (upsert), the
// position stream of entities other clients simulate (state) and ids to remove.
// A client simulates only the entities whose owner is its own id, and reports
// them in entity_state with the record's owner_epoch.
struct WorldUpdate {
  enum class Kind { settings, entities, area_clear, ambient_ack, player_damage } kind;
  Json body;
};

struct RosterResult {
  std::vector<EntityChange> changes;
  std::vector<std::string> messages;  // v6 gamemode text, in receive order
  std::vector<GameCommand> commands;  // v7, in receive order
  std::vector<WorldUpdate> world;     // v8, in receive order
  RosterError error = RosterError::none;
  std::string detail;  // server error code, offending id or malformed field
  bool ok() const { return error == RosterError::none; }
};

class Roster {
 public:
  // Apply one server message, in receive order. Any error must end the bridge.
  RosterResult apply(const Json& message);
  const std::optional<std::string>& local_id() const { return local_; }
  const std::optional<SpawnPoint>& spawn_point() const { return spawn_; }
  const std::map<std::string, PlayerState>& players() const { return known_; }
  int version() const { return version_; }
  // v5+ welcome "story": true when the server runs with VITA_STORY_COMPLETE (finished story, no
  // missions); the bridge applies it in the game. Servers older than the field mean false.
  bool story_completed() const { return story_completed_; }

 private:
  int version_ = 0;
  bool story_completed_ = false;
  bool advance(std::uint64_t tick, RosterResult& result);
  RosterResult snapshot(const Json& players, std::uint64_t tick);
  std::optional<std::string> local_;
  std::optional<SpawnPoint> spawn_;
  std::map<std::string, PlayerState> known_;
  std::uint64_t last_tick_ = 0;
};

// Contract for the future engine bridge. Implementations validate build
// identity and run engine calls on the game thread; addresses and layouts
// must come from evidence for that exact build. The bridge sends intent only,
// never positions or respawn coordinates.
class GameAdapter {
 public:
  virtual ~GameAdapter() = default;
  virtual const BuildIdentity& identity() const = 0;
  // Polled after welcome until true; then the client sends `ready`. Must be
  // true only from observed engine state: tutorial/first mission skipped and
  // the local character placed and controllable at the server's destination.
  // While engine_coordinates_verified is false a real bridge cannot return true.
  virtual bool poll_presence_ready() = 0;
  // Local movement intent, each component in [-1, 1].
  virtual void read_local_input(double& x, double& y) = 0;
  // Destination requested by the game (for example after death), if any.
  virtual std::optional<std::string> poll_respawn_request() = 0;
  // Apply one change from Roster::apply, in order.
  virtual void apply_change(const EntityChange& change) = 0;
  virtual void shutdown() = 0;
};
}  // namespace vita::client
