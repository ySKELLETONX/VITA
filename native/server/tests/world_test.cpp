// Unit tests for vita::World, ported from the former Rust reference world tests (archived).
#include "world.hpp"

#include <cmath>
#include <cstdlib>
#include <iostream>
#include <string>
#include <thread>

using vita::World;
using Json = nlohmann::json;

static int failures = 0;
#define CHECK(cond)                                                                     \
  do {                                                                                  \
    if (!(cond)) {                                                                      \
      std::cerr << __FILE__ << ":" << __LINE__ << ": CHECK failed: " #cond << "\n";    \
      ++failures;                                                                       \
    }                                                                                   \
  } while (0)
#define CHECK_EQ(a, b) CHECK((a) == (b))

static std::string join(World& w, const std::string& room, const std::string& name) {
  std::string id;
  auto error = w.reserve(room, name, id, 0);
  if (!error.empty()) return error;
  auto activated = w.activate(id);
  if (!activated.empty()) return activated;
  return id;
}
static constexpr float step_distance = 8.0f / 20.0f;

static Json player(World& w, const std::string& viewer, const std::string& id) {
  std::string error;
  auto out = w.outbound(viewer, error);
  for (auto& p : out.back()["players"]) if (p["id"] == id) return p;
  return {};
}

static void flood_does_not_change_simulation_speed_and_replay_is_rejected() {
  World w;
  auto id = join(w, "one", "Alice");
  for (uint64_t seq = 1; seq <= 100; ++seq) CHECK(w.input(id, seq, 1, 1).empty());
  CHECK_EQ(w.input(id, 99, 0, 0), "stale_input");
  w.step();
  auto p = w.remove(id, "quit");
  CHECK(p.has_value());
  CHECK(std::abs(std::hypot(p->x, p->y) - step_distance) < 0.0001f);
  CHECK_EQ(p->ack_seq, 100u);
}

static void rooms_are_isolated_and_capacity_is_bounded() {
  World w;
  for (size_t i = 0; i < vita::room_capacity; ++i) CHECK_EQ(join(w, "one", "A").size(), 36u);
  CHECK_EQ(join(w, "one", "B"), "room_full");
  auto carol = join(w, "two", "C");
  std::string error;
  auto out = w.outbound(carol, error);
  CHECK(error.empty());
  CHECK_EQ(out.back()["players"].size(), 1u);
  CHECK_EQ(out.back()["players"][0]["name"], "C");
  CHECK_EQ(w.rooms(), 2u);
}

static void expired_input_stops_player() {
  World w;
  auto id = join(w, "one", "Alice");
  CHECK(w.input(id, 1, 1, 0).empty());
  std::this_thread::sleep_for(std::chrono::milliseconds(300));
  w.step();
  auto p = w.remove(id, "quit");
  CHECK(p && p->x == 0 && p->y == 0);
}

static void respawn_resets_movement_and_shares_input_sequence() {
  World w;
  auto id = join(w, "one", "Alice");
  auto other = join(w, "one", "Bob");
  CHECK(w.input(id, 4, 1, 0).empty());
  CHECK(w.input(other, 1, 0, 1).empty());
  w.step();
  auto before = player(w, other, id);
  CHECK(before["simulation"]["position"]["x"].get<float>() > 0);
  CHECK_EQ(before["spawn_epoch"], 1);
  CHECK_EQ(before["respawn_seq"], 0);
  for (uint64_t seq : {0ull, 3ull, 4ull}) {
    CHECK_EQ(w.respawn(id, seq), "stale_respawn");
    CHECK_EQ(player(w, other, id), before);
  }
  CHECK(w.respawn(id, 5).empty());
  auto after = player(w, other, id);
  CHECK_EQ(after["simulation"]["position"]["x"], 0.0);
  CHECK_EQ(after["ack_seq"], 5);
  CHECK_EQ(after["respawn_seq"], 5);
  CHECK_EQ(after["spawn_epoch"], 2);
  CHECK_EQ(w.input(id, 4, 0, 0), "stale_input");
  CHECK_EQ(w.input(id, 5, 0, 0), "stale_input");
  CHECK_EQ(w.respawn(id, 5), "stale_respawn");
  for (int i = 0; i < 3; ++i) {
    w.step();
    auto p = player(w, other, id);
    CHECK_EQ(p["simulation"]["position"]["x"], 0.0);
    CHECK_EQ(p["simulation"]["position"]["y"], 0.0);
  }
  auto bob = player(w, other, other);
  CHECK(bob["simulation"]["position"]["y"].get<float>() > step_distance);
  CHECK_EQ(bob["ack_seq"], 1);
  CHECK_EQ(bob["spawn_epoch"], 1);
  CHECK(w.input(id, 6, -1, 0).empty());
  w.step();
  auto resumed = player(w, other, id);
  CHECK(resumed["simulation"]["position"]["x"].get<float>() < 0);
  CHECK_EQ(resumed["ack_seq"], 6);
  CHECK_EQ(resumed["respawn_seq"], 5);
  CHECK_EQ(w.respawn("00000000-0000-4000-8000-000000000000", 1), "unknown_player");
  CHECK_EQ(w.respawn(id, vita::max_seq + 1), "invalid_sequence");
  CHECK_EQ(w.input(id, UINT64_MAX, 0, 0), "invalid_sequence");
  CHECK(w.respawn(id, vita::max_seq).empty());
  CHECK_EQ(w.respawn(id, vita::max_seq), "stale_respawn");
  CHECK_EQ(w.input(id, 1, 0, 0), "stale_input");
}

static void respawn_at_spawn_is_still_observable() {
  World w;
  auto id = join(w, "one", "Alice");
  auto peer = join(w, "one", "Bob");
  std::string error;
  w.outbound(peer, error);
  CHECK(w.respawn(id, 1).empty());
  auto out = w.outbound(peer, error);
  CHECK_EQ(out.size(), 1u);
  auto alice = player(w, peer, id);
  CHECK_EQ(alice["simulation"]["position"]["x"], 0.0);
  CHECK_EQ(alice["spawn_epoch"], 2);
  CHECK_EQ(alice["respawn_seq"], 1);
}

static void reserved_players_are_invisible_and_leave_silently() {
  World w;
  auto peer = join(w, "one", "Bob");
  std::string pending;
  CHECK(w.reserve("one", "Alice", pending, 0).empty());
  CHECK_EQ(w.input(pending, 1, 0, 0), "unknown_player");
  CHECK_EQ(w.respawn(pending, 1), "unknown_player");
  std::string error;
  w.outbound(pending, error);
  CHECK_EQ(error, "unknown_player");
  w.step();
  error.clear();
  auto out = w.outbound(peer, error);
  CHECK_EQ(out.size(), 1u);
  CHECK_EQ(out.back()["players"].size(), 1u);
  CHECK(w.remove(pending, "connection_lost").has_value());
  CHECK_EQ(w.outbound(peer, error).size(), 1u);
  CHECK_EQ(w.size(), 1u);
}

static void join_and_leave_events_precede_snapshots_and_stay_in_room() {
  World w;
  auto bob = join(w, "one", "Bob");
  auto carol = join(w, "two", "Carol");
  std::string error;
  CHECK_EQ(w.outbound(bob, error).size(), 1u);
  w.outbound(carol, error);
  auto alice = join(w, "one", "Alice");
  CHECK_EQ(w.activate(alice), "already_active");
  auto out = w.outbound(bob, error);
  CHECK_EQ(out.size(), 2u);
  CHECK_EQ(out[0]["type"], "player_joined");
  CHECK_EQ(out[0]["id"], alice);
  CHECK_EQ(out[0]["name"], "Alice");
  CHECK_EQ(out[1]["type"], "snapshot");
  CHECK_EQ(out[1]["players"].size(), 2u);
  CHECK_EQ(w.outbound(alice, error).size(), 1u);
  w.remove(alice, "timeout");
  CHECK(!w.remove(alice, "timeout").has_value());
  out = w.outbound(bob, error);
  CHECK_EQ(out.size(), 2u);
  CHECK_EQ(out[0]["type"], "player_left");
  CHECK_EQ(out[0]["id"], alice);
  CHECK_EQ(out[0]["reason"], "timeout");
  CHECK_EQ(out[1]["players"].size(), 1u);
  CHECK_EQ(w.outbound(carol, error).size(), 1u);
  error.clear();
  w.outbound(alice, error);
  CHECK_EQ(error, "unknown_player");
}

static void stalled_connection_is_dropped_instead_of_buffering_forever() {
  World w;
  auto stalled = join(w, "one", "Slow");
  for (size_t i = 0; i <= vita::event_backlog; ++i) {
    auto id = join(w, "one", "Churn");
    w.remove(id, "quit");
  }
  std::string error;
  w.outbound(stalled, error);
  CHECK_EQ(error, "event_backlog");
}

static void snapshot_wire_format_matches_protocol_v4() {
  World w;
  auto id = join(w, "one", "Alice");
  std::string error;
  auto out = w.outbound(id, error);
  auto& p = out.back()["players"][0];
  CHECK_EQ(out.back()["type"], "snapshot");
  CHECK(out.back().contains("tick"));
  CHECK_EQ(p.size(), 6u);
  for (auto key : {"id", "name", "ack_seq", "spawn_epoch", "respawn_seq", "simulation"}) CHECK(p.contains(key));
  CHECK_EQ(p["simulation"].size(), 1u);
  CHECK_EQ(p["simulation"]["position"].size(), 2u);
}

static void gamemode_messages_are_bounded_targeted_and_versioned() {
  World w;
  auto alice = join(w, "one", "Alice");
  auto bob = join(w, "one", "Bob");
  auto carol = join(w, "two", "Carol");
  w.set_version(alice, 6);
  w.set_version(bob, 5);
  w.set_version(carol, 6);
  std::string error;
  w.outbound(alice, error); w.outbound(bob, error); w.outbound(carol, error);
  CHECK(!w.gamemode_message("one", bob, "old client"));
  CHECK(!w.gamemode_message("one", carol, "wrong room"));
  CHECK(!w.gamemode_message("one", alice, ""));
  CHECK(!w.gamemode_message("one", alice, "bad\nline"));
  CHECK(!w.gamemode_message("one", alice, std::string(257, 'x')));
  CHECK(w.gamemode_message("one", alice, "Ol\xc3\xa1, Alice!"));
  auto out = w.outbound(alice, error);
  CHECK_EQ(out.size(), 2u);
  CHECK_EQ(out[0], (Json{{"type", "gamemode_message"}, {"tick", w.tick()}, {"text", "Ol\xc3\xa1, Alice!"}}));
  CHECK_EQ(w.outbound(bob, error).size(), 1u);
  CHECK_EQ(w.outbound(carol, error).size(), 1u);
  w.remove(alice, "quit");
  CHECK(!w.gamemode_message("one", alice, "late"));
}

int main() {
  flood_does_not_change_simulation_speed_and_replay_is_rejected();
  rooms_are_isolated_and_capacity_is_bounded();
  expired_input_stops_player();
  respawn_resets_movement_and_shares_input_sequence();
  respawn_at_spawn_is_still_observable();
  reserved_players_are_invisible_and_leave_silently();
  join_and_leave_events_precede_snapshots_and_stay_in_room();
  stalled_connection_is_dropped_instead_of_buffering_forever();
  snapshot_wire_format_matches_protocol_v4();
  gamemode_messages_are_bounded_targeted_and_versioned();
  if (failures) { std::cerr << failures << " world check(s) failed\n"; return 1; }
  std::cout << "world: 10 tests passed\n";
  return 0;
}
