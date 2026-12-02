// Ported from the former Rust reference tests (crate vita-game-adapter, now archived).
#include "roster.hpp"

#include <iostream>

using namespace vita::client;
using Kind = EntityChange::Kind;

static int failures = 0;
#define CHECK(cond)                                                                     \
  do {                                                                                  \
    if (!(cond)) {                                                                      \
      std::cerr << __FILE__ << ":" << __LINE__ << ": CHECK failed: " #cond << "\n";    \
      ++failures;                                                                       \
    }                                                                                   \
  } while (0)

static Json welcome(const std::string& id, int version = 4) {
  return {{"type", "welcome"}, {"version", version}, {"player_id", id}, {"room", "one"}, {"tick_hz", 20},
          {"respawn_point", {{"destination", "airport"}, {"position", {{"x", 0.0}, {"y", 0.0}}},
                             {"coordinate_space", "simulation"}, {"engine_coordinates_verified", false}}},
          {"ready_timeout_ms", 300000}};
}
static Json player(const std::string& id, double x, unsigned epoch, unsigned long long respawn_seq = 0) {
  return {{"id", id}, {"name", "P"}, {"ack_seq", 0}, {"spawn_epoch", epoch}, {"respawn_seq", respawn_seq},
          {"simulation", {{"position", {{"x", x}, {"y", 0.0}}}}}};
}
static Json snapshot(unsigned long long tick, Json players) {
  return {{"type", "snapshot"}, {"tick", tick}, {"players", std::move(players)}};
}

static const std::string me = "00000000-0000-4000-8000-000000000001";
static const std::string bob = "00000000-0000-4000-8000-000000000002";

static void spawn_update_respawn_and_leave_follow_the_server() {
  Roster r;
  CHECK(r.apply(snapshot(1, Json::array())).error == RosterError::not_welcomed);
  CHECK(r.apply(welcome(me)).ok());
  CHECK(r.apply(welcome(me)).error == RosterError::duplicate_welcome);

  auto changes = r.apply(snapshot(1, {player(me, 0, 1), player(bob, 0, 1)}));
  CHECK(changes.ok() && changes.changes.size() == 2);
  int locals = 0;
  for (auto& c : changes.changes) { CHECK(c.kind == Kind::spawn); locals += c.local; }
  CHECK(locals == 1);
  CHECK(r.apply(snapshot(1, {player(me, 0, 1), player(bob, 0, 1)})).changes.empty());
  auto moved = r.apply(snapshot(2, {player(me, 0, 1), player(bob, 0.4, 1)}));
  CHECK(moved.changes.size() == 1 && moved.changes[0].kind == Kind::update &&
        moved.changes[0].player.id == bob && !moved.changes[0].local);

  // Respawn back to the same coordinates is still a discrete respawn.
  auto respawned = r.apply(snapshot(3, {player(me, 0, 1), player(bob, 0, 2, 5)}));
  CHECK(respawned.changes.size() == 1 && respawned.changes[0].kind == Kind::respawn &&
        respawned.changes[0].player.id == bob && !respawned.changes[0].spawn.engine_coordinates_verified);
  auto regressed = r.apply(snapshot(4, {player(me, 0, 1), player(bob, 0, 1)}));
  CHECK(regressed.error == RosterError::epoch_regressed && regressed.detail == bob);

  Json left = {{"type", "player_left"}, {"tick", 4}, {"id", bob}, {"reason", "connection_lost"}};
  auto gone = r.apply(left);
  CHECK(gone.changes.size() == 1 && gone.changes[0].kind == Kind::despawn &&
        gone.changes[0].id == bob && gone.changes[0].reason == std::optional<std::string>("connection_lost"));
  CHECK(r.apply(left).changes.empty());  // repeated or unknown departures are idempotent
  CHECK(r.apply(snapshot(4, {player(me, 0, 1)})).changes.empty());
  CHECK(r.apply(snapshot(3, {player(me, 0, 1)})).error == RosterError::stale_tick);
  CHECK(r.apply(snapshot(5, Json::array())).error == RosterError::local_player_missing);
}

static void omission_without_event_still_despawns() {
  const std::string ghost = "00000000-0000-4000-8000-000000000003";
  Roster r;
  r.apply(welcome(me));
  r.apply(snapshot(1, {player(me, 0, 1), player(ghost, 0, 1)}));
  auto out = r.apply(snapshot(2, {player(me, 0, 1)}));
  CHECK(out.changes.size() == 1 && out.changes[0].kind == Kind::despawn &&
        out.changes[0].id == ghost && !out.changes[0].reason);
  CHECK(r.players().size() == 1);
}

static void rejects_other_versions_malformed_input_and_surfaces_server_errors() {
  Roster r;
  auto old = r.apply(welcome(me, 3));
  CHECK(old.error == RosterError::version_mismatch && old.detail == "3");
  auto error = r.apply({{"type", "error"}, {"code", "idle_timeout"}});
  CHECK(error.error == RosterError::server_error && error.detail == "idle_timeout");
  CHECK(r.apply({{"type", "nonsense"}}).error == RosterError::malformed);
  r.apply(welcome(me));
  // v2-style flat position is rejected, not misread.
  Json v2 = {{"id", me}, {"name", "A"}, {"position", {{"x", 0}, {"y", 0}}}, {"ack_seq", 0}};
  CHECK(r.apply(snapshot(1, {v2})).error == RosterError::malformed);
  CHECK(r.apply(snapshot(1, {player(me, 0, 1), player(me, 0, 1)})).error == RosterError::malformed);
  CHECK(r.apply({{"type", "player_joined"}, {"id", bob}, {"name", "B"}}).error == RosterError::malformed);
}

static Json player5(const std::string& id, Json engine, unsigned epoch = 1) {
  auto p = player(id, 0, epoch);
  p["engine"] = std::move(engine);
  return p;
}
static Json pose(unsigned long long seq, double x, double y, double z, double heading) {
  return {{"pose_seq", seq}, {"pose", {{"position", {{"x", x}, {"y", y}, {"z", z}}}, {"heading", heading}}}};
}

static void v5_engine_poses_update_and_airport_is_carried_by_respawn() {
  Roster r;
  auto w = welcome(me, 5);
  w["engine_respawn_point"] = {{"destination", "airport"}, {"coordinate_space", "engine"},
                               {"pose", {{"position", {{"x", 10.0}, {"y", 20.0}}}, {"heading", 0.0}}}};
  CHECK(r.apply(w).error == RosterError::malformed);  // position without z
  w["engine_respawn_point"]["pose"]["position"]["z"] = 3.0;
  CHECK(r.apply(w).ok() && r.version() == 5);
  CHECK(r.spawn_point() && r.spawn_point()->engine && r.spawn_point()->engine->z == 3.0);

  auto first = r.apply(snapshot(1, {player5(me, nullptr), player5(bob, nullptr)}));
  CHECK(first.ok() && first.changes.size() == 2);
  auto moved = r.apply(snapshot(2, {player5(me, nullptr), player5(bob, pose(1, -1740.25, -4352.75, 1.5, 33))}));
  CHECK(moved.changes.size() == 1 && moved.changes[0].kind == Kind::update && moved.changes[0].player.engine &&
        moved.changes[0].player.engine->x == -1740.25 && moved.changes[0].player.pose_seq == 1);
  auto respawned = r.apply(snapshot(3, {player5(me, nullptr), player5(bob, pose(2, 10, 20, 3, 0), 2)}));
  CHECK(respawned.changes.size() == 1 && respawned.changes[0].kind == Kind::respawn &&
        respawned.changes[0].spawn.engine && respawned.changes[0].player.engine->z == 3.0);
  // v5 snapshots must carry the engine field; v4-shaped players are malformed.
  CHECK(r.apply(snapshot(4, {player(me, 0, 1), player(bob, 0, 2)})).error == RosterError::malformed);

  Roster missing;
  CHECK(missing.apply(welcome(me, 5)).error == RosterError::malformed);  // no engine_respawn_point
  Roster none;
  auto wn = welcome(me, 5);
  wn["engine_respawn_point"] = nullptr;
  CHECK(none.apply(wn).ok() && !none.spawn_point()->engine);
}

static void v7_commands_are_strict() {
  for (int version : {6, 7}) {
    Roster r;
    auto w = welcome(me, version);
    w["engine_respawn_point"] = nullptr;
    CHECK(r.apply(w).ok() && r.version() == version);
    const auto command = Json{{"type", "game_command"}, {"tick", 2}, {"id", 9}, {"op", "player.state"}, {"args", Json::object()}};
    auto result = r.apply(command);
    if (version == 6) { CHECK(result.error == RosterError::malformed); continue; }
    CHECK(result.ok() && result.commands.size() == 1 && result.commands[0].id == 9 && result.commands[0].op == "player.state");
    auto bad = command;
    bad["args"] = 1;
    CHECK(r.apply(bad).error == RosterError::malformed);
  }
}

static void v6_messages_are_ordered_and_strict() {
  Roster r;
  auto w = welcome(me, 6);
  w["engine_respawn_point"] = nullptr;
  CHECK(r.apply(w).ok() && r.version() == 6);
  auto first = r.apply(snapshot(1, {player5(me, nullptr)}));
  CHECK(first.ok() && first.changes.size() == 1);
  auto message = Json{{"type", "gamemode_message"}, {"tick", 2}, {"text", "Ol\xc3\xa1!"}};
  auto delivered = r.apply(message);
  CHECK(delivered.ok() && delivered.messages == std::vector<std::string>{"Ol\xc3\xa1!"});
  CHECK(r.apply(snapshot(1, {player5(me, nullptr)})).error == RosterError::stale_tick);
  CHECK(r.apply(Json{{"type", "gamemode_message"}, {"tick", 3}, {"text", "bad\nline"}}).error == RosterError::malformed);
  CHECK(r.apply(Json{{"type", "gamemode_message"}, {"tick", 3}, {"text", "x"}, {"extra", true}}).error == RosterError::malformed);
  CHECK(r.apply(Json{{"type", "gamemode_message"}, {"tick", 1}, {"text", "late"}}).error == RosterError::stale_tick);
  Roster old;
  CHECK(old.apply(welcome(me)).ok());
  CHECK(old.apply(message).error == RosterError::malformed);
  Roster v5;
  auto w5 = welcome(me, 5); w5["engine_respawn_point"] = nullptr;
  CHECK(v5.apply(w5).ok());
  CHECK(v5.apply(message).error == RosterError::malformed);
}

static void v5_welcome_carries_the_story_mode() {
  Roster old_server;
  auto w = welcome(me, 8);
  w["engine_respawn_point"] = nullptr;
  CHECK(old_server.apply(w).ok() && !old_server.story_completed());  // no field: the game's own save
  Roster done;
  w["story"] = "completed";
  CHECK(done.apply(w).ok() && done.story_completed());
  Roster game;
  w["story"] = "game";
  CHECK(game.apply(w).ok() && !game.story_completed());
  Roster bad;
  w["story"] = "yes";
  CHECK(bad.apply(w).error == RosterError::malformed && bad.apply(w).detail == "story");
}

int main() {
  spawn_update_respawn_and_leave_follow_the_server();
  omission_without_event_still_despawns();
  rejects_other_versions_malformed_input_and_surfaces_server_errors();
  v5_engine_poses_update_and_airport_is_carried_by_respawn();
  v5_welcome_carries_the_story_mode();
  v6_messages_are_ordered_and_strict();
  v7_commands_are_strict();
  if (failures) { std::cerr << failures << " roster check(s) failed\n"; return 1; }
  std::cout << "roster: 5 tests passed\n";
  return 0;
}
