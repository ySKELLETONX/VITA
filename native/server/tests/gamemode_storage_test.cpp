#include "storage.hpp"

#include <atomic>
#include <iostream>
#include <stdexcept>
#include <string>
#include <thread>
#include <vector>

namespace {
void check(bool condition, const char* message) {
  if (!condition) throw std::runtime_error(message);
}

void exercise(vita::Storage& storage) {
  using vita::Json;
  check(!storage.gamemode_get("arena", "room:one", "score"), "missing key must be absent");
  check(!storage.gamemode_put("arena", "room:one", "score", 5, 1), "update must not create");
  check(storage.gamemode_put("arena", "room:one", "score", Json{{"score", 1}}, 0) == 1,
        "first insert must have revision 1");
  check(!storage.gamemode_put("arena", "room:one", "score", 9, 0), "create must not overwrite");
  check(!storage.gamemode_get("arena", "room:two", "score"), "room scopes must be isolated");
  check(!storage.gamemode_get("other", "room:one", "score"), "mode scopes must be isolated");
  auto initial = storage.gamemode_get("arena", "room:one", "score");
  check(initial && initial->revision == 1 && initial->value == Json{{"score", 1}},
        "initial value must round-trip");
  check(storage.gamemode_put("arena", "room:one", "score", Json{{"score", 2}}, 1) == 2,
        "matching revision must update");
  check(!storage.gamemode_put("arena", "room:one", "score", 100, 1), "stale write must fail");
  check(storage.gamemode_get("arena", "room:one", "score")->value == Json{{"score", 2}},
        "stale write must leave value intact");

  std::atomic<int> winners{0};
  std::vector<std::thread> contenders;
  for (int i = 0; i < 8; ++i) {
    contenders.emplace_back([&storage, &winners, i] {
      if (storage.gamemode_put("arena", "room:one", "score", i, 2)) ++winners;
    });
  }
  for (auto& thread : contenders) thread.join();
  check(winners == 1, "concurrent compare-and-swap must have one winner");
  check(storage.gamemode_get("arena", "room:one", "score")->revision == 3,
        "concurrent writes must advance one revision");

  bool invalid_key = false, invalid_revision = false, oversized = false;
  try { storage.gamemode_get("arena", "room:one", "bad/key"); }
  catch (const std::invalid_argument&) { invalid_key = true; }
  try { storage.gamemode_put("arena", "room:one", "score", 0, -1); }
  catch (const std::invalid_argument&) { invalid_revision = true; }
  try { storage.gamemode_put("arena", "room:one", "score", std::string(16385, 'x'), 3); }
  catch (const std::invalid_argument&) { oversized = true; }
  check(invalid_key && invalid_revision && oversized, "invalid inputs must be rejected");
}
}  // namespace

int main(int argc, char** argv) {
  try {
    vita::Storage memory;
    exercise(memory);
    check(!vita::Storage{}.gamemode_get("arena", "room:one", "score"),
          "new memory storage must start empty");
    if (argc == 2) {
      vita::Storage file(argv[1]);
      check(file.initialize() == std::vector<std::int64_t>({1, 2, 3, 4}),
            "fresh database must apply every migration");
      exercise(file);
      vita::Storage restarted(argv[1]);
      check(restarted.initialize().empty(), "restart must not reapply migrations");
      auto saved = restarted.gamemode_get("arena", "room:one", "score");
      check(saved && saved->revision == 3 && saved->value.is_number_integer(),
            "value must survive a new Storage instance");
    } else if (argc != 1) {
      throw std::invalid_argument("usage: vita_gamemode_storage_test [database_file]");
    }
    std::cout << "gamemode storage passed\n";
    return 0;
  } catch (const std::exception& e) {
    std::cerr << "gamemode storage failed: " << e.what() << '\n';
    return 1;
  }
}
