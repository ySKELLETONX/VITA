// Unit tests for vita::SharedRoom (protocol v8 shared world).
#include "shared_world.hpp"

#include <cmath>
#include <iostream>
#include <string>

using namespace vita;
using namespace std::chrono_literals;

static int failures = 0;
#define CHECK(cond)                                                                     \
  do {                                                                                  \
    if (!(cond)) {                                                                      \
      std::cerr << __FILE__ << ":" << __LINE__ << ": CHECK failed: " #cond << "\n";    \
      ++failures;                                                                       \
    }                                                                                   \
  } while (0)
#define CHECK_EQ(a, b) CHECK((a) == (b))

static const std::string MODEL = "00112233445566ff";
static Json at(double x, double y, double z = 0) { return {{"x", x}, {"y", y}, {"z", z}}; }
static Json state(std::uint64_t id, std::uint32_t epoch, double x, double y) {
  return {{"id", id}, {"epoch", epoch}, {"position", at(x, y)}, {"rotation", {0, 0, 0, 1}}, {"velocity", at(0, 0)}};
}
static const Entity& get(const SharedRoom& r, std::uint64_t id) { return r.entities().at(id); }
static std::size_t count(const std::vector<EntityEvent>& events, const std::string& kind) {
  std::size_t n = 0;
  for (const auto& e : events) n += e.event == kind;
  return n;
}

static void the_clock_is_the_same_for_late_joiners() {
  SharedRoom r("a");
  const auto t0 = Clock::now();
  CHECK(r.settings(t0)["time"].is_null());
  CHECK_EQ(r.set({{"time", {{"seconds", 86000.0}, {"scale", 60.0}, {"frozen", false}}}}, t0), "");
  CHECK(std::abs(r.settings(t0 + 5s)["time"]["seconds"].get<double>() - 86300.0) < 1e-6);
  CHECK(std::abs(r.settings(t0 + 10s)["time"]["seconds"].get<double>() - 200.0) < 1e-6);  // past midnight
  CHECK_EQ(r.set({{"time", {{"seconds", 3600.0}, {"scale", 60.0}, {"frozen", true}}}}, t0), "");
  CHECK_EQ(r.settings(t0 + 1h)["time"]["seconds"].get<double>(), 3600.0);
  CHECK_EQ(r.set({{"time", nullptr}}, t0), "");
  CHECK(r.settings(t0)["time"].is_null());
}

static void weather_reports_how_far_the_transition_went() {
  SharedRoom r("a");
  const auto t0 = Clock::now();
  CHECK_EQ(r.set({{"weather", {{"type", "614a1f91"}, {"transition_ms", 10000}}}}, t0), "");
  CHECK_EQ(r.settings(t0 + 4s)["weather"]["elapsed_ms"], 4000);
  CHECK_EQ(r.settings(t0 + 60s)["weather"]["elapsed_ms"], 10000);
}

static void settings_are_validated_and_all_or_nothing() {
  SharedRoom r("a");
  const auto now = Clock::now();
  const auto before = r.revision();
  CHECK_EQ(r.set({{"wind", {{"speed", 5}, {"direction", 90}}}, {"police", {{"mode", "x"}, {"max_level", 1}}}}, now), "invalid_police");
  CHECK(r.settings(now)["wind"].is_null());
  CHECK_EQ(r.revision(), before);
  CHECK_EQ(r.set({{"nope", nullptr}}, now), "unknown_setting");
  CHECK_EQ(r.set(Json::object(), now), "invalid_settings");
  CHECK_EQ(r.set(Json::array(), now), "invalid_settings");
  CHECK_EQ(r.set({{"time", 5}}, now), "invalid_time");
  CHECK_EQ(r.set({{"time", {{"seconds", 86400}, {"scale", 1}, {"frozen", false}}}}, now), "invalid_time");
  CHECK_EQ(r.set({{"weather", {{"type", "SUNNY"}, {"transition_ms", 0}}}}, now), "invalid_weather");
  CHECK_EQ(r.set({{"traffic", {{"enabled", true}, {"density", 1.5}, {"parked", 1}, {"shared", false}}}}, now), "invalid_traffic");
  CHECK_EQ(r.set({{"pedestrians", {{"density", 0.5}}}}, now), "invalid_pedestrians");
  CHECK_EQ(r.set({{"police", {{"mode", "capped"}, {"max_level", 2}}}}, now), "");
  CHECK_EQ(r.set({{"hidden", {{{"model", MODEL}, {"position", at(1, 2, 3)}, {"radius", 1.0}}}}}, now), "");
  Json many = Json::array();
  for (std::size_t i = 0; i <= max_hidden_objects; ++i) many.push_back({{"model", MODEL}, {"position", at(1, 2)}, {"radius", 1.0}});
  CHECK_EQ(r.set({{"hidden", many}}, now), "invalid_hidden");
  CHECK_EQ(r.set({{"hidden", {{{"model", "x"}, {"position", at(1, 2)}, {"radius", 1.0}}}}}, now), "invalid_hidden");
}

static void entities_are_validated_and_bounded() {
  SharedRoom r("a");
  std::uint64_t id = 0;
  CHECK_EQ(r.create({{"kind", "ghost"}, {"position", at(0, 0)}}, id), "invalid_entity");
  CHECK_EQ(r.create({{"kind", "object"}, {"position", at(0, 0)}}, id), "invalid_model");
  CHECK_EQ(r.create({{"kind", "npc"}}, id), "invalid_position");
  CHECK_EQ(r.create({{"kind", "npc"}, {"position", at(1e9, 0)}}, id), "invalid_position");
  CHECK_EQ(r.create({{"kind", "npc"}, {"position", at(0, 0)}, {"owner", "x"}}, id), "invalid_entity");
  CHECK_EQ(r.create({{"kind", "vehicle"}, {"model", MODEL}, {"position", at(0, 0)}, {"task", {{"type", "go_to"}}}}, id), "invalid_task");
  CHECK(r.entities().empty());
  for (std::size_t i = 0; i < max_room_entities; ++i) CHECK_EQ(r.create({{"kind", "npc"}, {"position", at(0, 0)}}, id), "");
  CHECK_EQ(r.create({{"kind", "npc"}, {"position", at(0, 0)}}, id), "limit");
  CHECK_EQ(r.remove(id), "");
  CHECK_EQ(r.remove(id), "unknown_entity");
  const auto last = id;
  CHECK_EQ(r.create({{"kind", "object"}, {"model", MODEL}, {"position", at(0, 0)}, {"heading", 90}}, id), "");
  CHECK(id > last);  // ids are never reused
  CHECK(get(r, id).frozen);
  CHECK(std::abs(get(r, id).q[2] + std::sqrt(0.5)) < 1e-9);  // 90 degrees is clockwise
  CHECK_EQ(r.update(id, {{"rotation", {0, 0, 0, 2}}}), "invalid_rotation");
  CHECK_EQ(r.update(id, {{"health", 5}}), "invalid_health");
  CHECK_EQ(r.update(id, {{"visible", false}, {"collision", false}}), "");
  CHECK(!get(r, id).visible && !get(r, id).collision);
}

static void ownership_goes_to_the_nearest_and_moves_with_hysteresis() {
  SharedRoom r("a");
  std::uint64_t id = 0, thing = 0;
  r.create({{"kind", "npc"}, {"position", at(0, 0)}}, id);
  r.create({{"kind", "object"}, {"model", MODEL}, {"position", at(0, 0)}}, thing);
  SharedPlayer a{"a", 50, 0, 0, true}, b{"b", 100, 0, 0, true}, spectator{"c", 1, 0, 0, false};
  r.assign({a, b, spectator});
  CHECK_EQ(get(r, id).owner, "a");  // c is nearest but cannot simulate
  CHECK_EQ(get(r, thing).owner, "");
  const auto epoch = get(r, id).owner_epoch;
  b.x = 40;  // closer, but not clearly: no handover
  r.assign({a, b});
  CHECK_EQ(get(r, id).owner, "a");
  a.x = 120;
  r.assign({a, b});
  CHECK_EQ(get(r, id).owner, "b");
  CHECK_EQ(get(r, id).owner_epoch, epoch + 1);
  // A state the old owner had in flight is ignored; the new owner's counts.
  CHECK_EQ(r.owner_state("a", state(id, epoch, 9, 9)), "");
  CHECK_EQ(get(r, id).x, 0);
  CHECK_EQ(r.owner_state("b", state(id, epoch, 9, 9)), "");
  CHECK_EQ(get(r, id).x, 0);
  CHECK_EQ(r.owner_state("b", state(id, epoch + 1, 9, 9)), "");
  CHECK_EQ(get(r, id).x, 9);
  r.forget("b");
  CHECK_EQ(get(r, id).owner, "");
  r.assign({a});
  CHECK_EQ(get(r, id).owner, "a");
  a.x = 5000;
  r.assign({a});
  CHECK_EQ(get(r, id).owner, "");  // too far to simulate: it stays where it was
  CHECK(r.entities().count(id));
}

static void a_server_move_discards_states_in_flight() {
  SharedRoom r("a");
  std::uint64_t id = 0;
  r.create({{"kind", "npc"}, {"position", at(0, 0)}}, id);
  r.assign({{"a", 0, 0, 0, true}});
  const auto epoch = get(r, id).owner_epoch;
  CHECK_EQ(r.update(id, {{"position", at(100, 0)}}), "");
  r.owner_state("a", state(id, epoch, 1, 0));
  CHECK_EQ(get(r, id).x, 100);
  CHECK_EQ(get(r, id).owner, "a");
  CHECK_EQ(r.owner_state("a", {{"id", id}}), "invalid_message");
  auto bad = state(id, epoch, 1, 0);
  bad["velocity"]["x"] = 1e9;
  CHECK_EQ(r.owner_state("a", bad), "invalid_message");
}

static void health_death_and_reaction_are_the_servers() {
  SharedRoom r("a");
  std::uint64_t id = 0;
  r.create({{"kind", "npc"}, {"position", at(0, 0)}, {"health", 100}, {"reaction", "flee"}}, id);
  CHECK_EQ(get(r, id).max_health, 100);
  const SharedPlayer near{"a", 10, 0, 0, true}, far{"b", 4000, 0, 0, true};
  CHECK_EQ(r.damage(id, 30, "b", &far), "too_far");
  CHECK_EQ(r.damage(id, 30, "a", &near), "");
  CHECK_EQ(get(r, id).health, 70);
  CHECK_EQ(get(r, id).task["type"], "flee");
  CHECK_EQ(get(r, id).task["from"]["x"], 10);
  CHECK_EQ(r.update(id, {{"invincible", true}}), "");
  CHECK_EQ(r.damage(id, 30, "a", &near), "");
  CHECK_EQ(get(r, id).health, 70);
  r.update(id, {{"invincible", false}});
  r.take_events();
  CHECK_EQ(r.damage(id, 500, "a", &near), "");
  CHECK_EQ(r.damage(id, 500, "a", &near), "");  // already dead: nothing happens twice
  CHECK(get(r, id).dead);
  CHECK_EQ(get(r, id).task["type"], "stand");
  auto events = r.take_events();
  CHECK_EQ(count(events, "died"), 1u);
  CHECK_EQ(count(events, "damaged"), 1u);
  CHECK_EQ(events.back().player, "a");
  r.update(id, {{"health", 50}, {"task", {{"type", "heading"}, {"degrees", 90}}}});
  CHECK(!get(r, id).dead);
  r.update(id, {{"health", 0}});  // killed by a script: the task ends too
  CHECK(get(r, id).dead);
  CHECK_EQ(get(r, id).task["type"], "stand");
  CHECK_EQ(r.update(id, {{"health", 50}}), "");
  CHECK(!get(r, id).dead);
  CHECK_EQ(r.damage(id, 0, "a", &near), "invalid_damage");
}

static void finished_tasks_are_reported_once() {
  SharedRoom r("a");
  std::uint64_t id = 0;
  r.create({{"kind", "npc"}, {"position", at(0, 0)}, {"task", {{"type", "go_to"}, {"to", at(5, 5)}, {"speed", 1}}}}, id);
  r.assign({{"a", 0, 0, 0, true}});
  r.take_events();
  auto s = state(id, get(r, id).owner_epoch, 5, 5);
  s["task_done"] = get(r, id).task_id;
  CHECK_EQ(r.owner_state("a", s), "");
  CHECK_EQ(r.owner_state("a", s), "");
  CHECK_EQ(count(r.take_events(), "task_done"), 1u);
  CHECK_EQ(get(r, id).task["type"], "stand");
}

static void streams_follow_distance_and_carry_only_changes() {
  SharedRoom r("a");
  std::uint64_t id = 0, away = 0;
  r.create({{"kind", "npc"}, {"position", at(0, 0)}}, id);
  r.create({{"kind", "npc"}, {"position", at(3000, 0)}}, away);
  SharedPlayer a{"a", 0, 0, 0, true}, b{"b", 10, 0, 0, true};
  r.assign({a});
  auto first = r.stream(a, 1, true);
  CHECK_EQ(first.size(), 1u);
  CHECK_EQ(first[0]["upsert"].size(), 1u);
  CHECK_EQ(first[0]["upsert"][0]["id"], id);
  CHECK_EQ(first[0]["upsert"][0]["owner"], "a");
  CHECK(r.stream(a, 2, true).empty());
  CHECK_EQ(r.stream(b, 2, true)[0]["upsert"].size(), 1u);
  r.owner_state("a", state(id, get(r, id).owner_epoch, 1, 0));
  CHECK(r.stream(a, 3, true).empty());  // the owner does not get its own motion back
  CHECK(r.stream(b, 3, false).empty());
  auto moved = r.stream(b, 4, true);
  CHECK_EQ(moved[0]["state"].size(), 1u);
  CHECK(moved[0]["upsert"].empty());
  b.x = 440;  // between the enter and leave radii: kept
  CHECK(r.stream(b, 5, true).empty());
  b.x = 500;
  CHECK_EQ(r.stream(b, 6, true)[0]["remove"], Json::array({id}));
  r.remove(id);
  CHECK_EQ(r.stream(a, 7, true)[0]["remove"], Json::array({id}));
  for (int i = 0; i < 100; ++i) r.create({{"kind", "npc"}, {"position", at(1, 1)}}, id);
  std::size_t total = 0;
  for (auto& m : r.stream(a, 8, true)) {
    CHECK(m["upsert"].size() <= 32);
    total += m["upsert"].size();
  }
  CHECK_EQ(total, 100u);
}

static void shared_traffic_has_one_host_per_group_and_hands_cars_over() {
  SharedRoom r("a");
  SharedPlayer a{"a", 0, 0, 0, true}, b{"b", 100, 0, 0, true}, c{"c", 5000, 0, 0, true};
  Json ack;
  Json offer = {{"type", "ambient"}, {"add", {{{"key", "1"}, {"model", MODEL}, {"position", at(10, 0)}, {"rotation", {0, 0, 0, 1}}}}},
                {"remove", Json::array()}};
  r.assign({a, b, c});
  CHECK_EQ(r.offer("a", offer, ack), "");
  CHECK(ack["ids"].empty());  // the room does not share traffic
  r.set({{"traffic", {{"enabled", true}, {"density", 1}, {"parked", 1}, {"shared", true}}}}, Clock::now());
  r.assign({a, b, c});
  CHECK(r.ambient_host("a") && !r.ambient_host("b") && r.ambient_host("c"));
  CHECK_EQ(r.host_of("b"), "a");
  CHECK_EQ(r.offer("b", offer, ack), "");
  CHECK(ack["ids"].empty());  // not the host
  CHECK_EQ(r.offer("a", offer, ack), "");
  CHECK_EQ(ack["ids"].size(), 1u);
  const auto id = ack["ids"]["1"].get<std::uint64_t>();
  CHECK(get(r, id).ambient && get(r, id).owner == "a");
  CHECK_EQ(get(r, id).task["type"], "drive_wander");
  // The host leaves: the other client nearby becomes host and drives the car on.
  r.forget("a");
  r.assign({b, c});
  CHECK(r.ambient_host("b"));
  CHECK_EQ(get(r, id).owner, "b");
  offer["add"] = Json::array();
  offer["remove"] = {id};
  CHECK_EQ(r.offer("c", offer, ack), "");
  CHECK(r.entities().count(id));  // only its owner may drop it
  // Nobody left near it: ambient cars end instead of staying forever.
  r.forget("b");
  r.assign({c});
  CHECK(!r.entities().count(id));
  Json many = Json::array();
  for (int i = 0; i < 16; ++i)
    many.push_back({{"key", std::to_string(i)}, {"model", MODEL}, {"position", at(5000, 0)}, {"rotation", {0, 0, 0, 1}}});
  for (int i = 0; i < 4; ++i) CHECK_EQ(r.offer("c", {{"type", "ambient"}, {"add", many}, {"remove", Json::array()}}, ack), "");
  CHECK_EQ(r.entities().size(), max_ambient_per_host);
  many[0].erase("model");
  CHECK_EQ(r.offer("c", {{"type", "ambient"}, {"add", many}, {"remove", Json::array()}}, ack), "invalid_message");
}

int main() {
  the_clock_is_the_same_for_late_joiners();
  weather_reports_how_far_the_transition_went();
  settings_are_validated_and_all_or_nothing();
  entities_are_validated_and_bounded();
  ownership_goes_to_the_nearest_and_moves_with_hysteresis();
  a_server_move_discards_states_in_flight();
  health_death_and_reaction_are_the_servers();
  finished_tasks_are_reported_once();
  streams_follow_distance_and_carry_only_changes();
  shared_traffic_has_one_host_per_group_and_hands_cars_over();
  if (failures) { std::cerr << failures << " shared world check(s) failed\n"; return 1; }
  std::cout << "shared world: 10 tests passed\n";
  return 0;
}
