// Gamemode bridge smoke: real Node.js and .NET workers through the C++ bridge.
// argv: node runner.mjs arena.mjs dotnet Runner.dll PrivateLobby.dll
#include "bridge.hpp"
#include "platform.hpp"
#include "storage.hpp"

#include <chrono>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

#ifdef _WIN32
#include <shellapi.h>
#endif

using vita::scripting::Admission;
using vita::scripting::Bridge;
using vita::scripting::Event;

static int failures = 0;
static void check(bool ok, const std::string& what) {
  if (!ok) { std::cerr << "FAILED: " << what << "\n"; ++failures; }
}

namespace {
// main's argv uses the ANSI code page on Windows; Bridge expects UTF-8 (folders with accents).
std::vector<std::string> utf8_arguments(int argc, char** argv) {
#ifdef _WIN32
  (void)argc; (void)argv;
  int count = 0;
  wchar_t** wide = CommandLineToArgvW(GetCommandLineW(), &count);
  if (!wide) throw std::runtime_error("CommandLineToArgvW failed");
  std::vector<std::string> out;
  for (int i = 0; i < count; ++i) out.push_back(vita::platform::text(std::filesystem::path(wide[i])));
  LocalFree(wide);
  return out;
#else
  return {argv, argv + argc};
#endif
}
}  // namespace

int main(int argc, char** raw_argv) {
  const auto argv = utf8_arguments(argc, raw_argv);
  if (argc != 9) {
    std::cerr << "usage: node runner.mjs arena.mjs dotnet Runner.dll PrivateLobby.dll storage-fixture.mjs CSharpAsyncFixture.dll\n";
    return 2;
  }
  Bridge js({argv[1], argv[2], argv[3]});
  Bridge cs({argv[4], argv[5], argv[6]});

  auto js_ok = js.admit(Admission{"arena", "Alice", 2});
  auto js_closed = js.admit(Admission{"lobby", "Alice", 0});
  auto js_full = js.admit(Admission{"arena", "Alice", 8});
  check(js_ok.ok() && js_ok.decision.allow, "JS admits arena: " + js_ok.error);
  check(js_closed.ok() && !js_closed.decision.allow && js_closed.decision.reason == "room_closed", "JS room_closed");
  check(js_full.ok() && !js_full.decision.allow && js_full.decision.reason == "room_full", "JS room_full");

  auto cs_ok = cs.admit(Admission{"lobby", "Alice", 1});
  auto cs_closed = cs.admit(Admission{"arena", "Alice", 0});
  auto cs_full = cs.admit(Admission{"lobby", "Alice", 4});
  check(cs_ok.ok() && cs_ok.decision.allow, "C# admits lobby: " + cs_ok.error);
  check(cs_closed.ok() && !cs_closed.decision.allow && cs_closed.decision.reason == "room_closed", "C# room_closed");
  check(cs_full.ok() && !cs_full.decision.allow && cs_full.decision.reason == "room_full", "C# room_full");

  Event joined{Event::Type::player_joined, "arena", "00000000-0000-4000-8000-000000000001", "Alice", "", 7, 0, 1};
  auto js_event = js.dispatch(joined);
  check(js_event.ok() && js_event.logs.size() == 1 && js_event.logs[0] == "Alice joined arena",
        "JS player_joined log: " + js_event.error);
  check(js_event.messages.size() == 1 && js_event.messages[0].player_id == joined.player_id &&
        js_event.messages[0].text == "Welcome to arena, Alice!", "JS targeted message");
  Event respawn{Event::Type::respawn, "lobby", "00000000-0000-4000-8000-000000000001", "Alice", "", 9, 3, 2};
  auto cs_event = cs.dispatch(respawn);
  check(cs_event.ok() && cs_event.logs.size() == 1 && cs_event.logs[0] == "Alice respawned: epoch 2, seq 3",
        "C# respawn log: " + cs_event.error);
  check(cs_event.messages.size() == 1 && cs_event.messages[0].player_id == respawn.player_id &&
        cs_event.messages[0].text == "Respawned at the airport.", "C# targeted message");
  Event left{Event::Type::player_left, "lobby", "00000000-0000-4000-8000-000000000001", "Alice", "quit", 10, 3, 2};
  auto cs_left = cs.dispatch(left);
  check(cs_left.ok() && cs_left.logs.size() == 1, "C# player_left log: " + cs_left.error);
  // A committed event that violates the event schema is refused by the runner.
  Event bad_respawn{Event::Type::respawn, "lobby", "00000000-0000-4000-8000-000000000001", "Alice", "", 9, 0, 1};
  check(!js.dispatch(bad_respawn).ok(), "JS rejects respawn without seq/epoch");

  Bridge malformed({argv[1], "-e", "process.stdout.write('{}\\n')"});
  auto bad = malformed.admit(Admission{"arena", "Alice", 0});
  check(!bad.ok() && !bad.decision.allow, "malformed worker output fails closed");
  Bridge bad_message({argv[1], "-e", "process.stdin.resume();process.stdin.on('end',()=>process.stdout.write(JSON.stringify({bridge_version:1,decision:'allow',reject_code:'',logs:[],messages:[{player_id:'00000000-0000-4000-8000-000000000001',text:'bad\\nline'}]})+'\\n'))"});
  auto rejected = bad_message.dispatch(joined);
  check(!rejected.ok() && rejected.messages.empty(), "invalid message rejects entire worker response");
  Bridge hung({argv[1], "-e", "setInterval(() => {}, 1000)"}, std::chrono::milliseconds(300));
  auto timed_out = hung.admit(Admission{"arena", "Alice", 0});
  check(!timed_out.ok() && !timed_out.decision.allow && timed_out.error == "worker timeout", "hung worker times out");

  vita::Storage memory;
  auto storage_call = [&memory](std::string mode) {
    return [&memory, mode](const std::string& room, const std::string& operation,
        const std::string& key, const std::string& json, std::int64_t expected) {
      vita::scripting::StorageReply reply;
      const auto scope = "room:" + room;
      if (operation == "get") {
        auto value = memory.gamemode_get(mode, scope, key);
        if (value) { reply.found = true; reply.json = value->value.dump(); reply.revision = value->revision; }
      } else if (operation == "put") {
        auto revision = memory.gamemode_put(mode, scope, key, vita::Json::parse(json), expected);
        if (revision) { reply.found = true; reply.revision = *revision; }
      }
      return reply;
    };
  };
  Bridge js_storage({argv[1], argv[2], argv[7]}, std::chrono::milliseconds(2000), storage_call("js"));
  Bridge cs_storage({argv[4], argv[5], argv[8]}, std::chrono::milliseconds(2000), storage_call("csharp"));
  for (auto* bridge : {&js_storage, &cs_storage}) {
    auto created = bridge->admit(Admission{"storage", "Alice", 0});
    check(created.ok() && created.decision.allow, "storage create through worker: " + created.error);
    auto updated = bridge->admit(Admission{"storage", "Alice", 0});
    check(updated.ok() && updated.decision.allow, "storage update through fresh worker: " + updated.error);
    Event stored_joined = joined; stored_joined.room = "storage";
    auto conflict = bridge->dispatch(stored_joined);
    check(conflict.ok() && conflict.logs == std::vector<std::string>{"conflict"},
          "stale create reports conflict: " + conflict.error);
    Event stored_left = left; stored_left.room = "storage";
    auto read = bridge->dispatch(stored_left);
    check(read.ok() && read.logs == std::vector<std::string>{"counter:2"},
          "new worker reads committed value: " + read.error);
  }
  for (const auto& mode : {"js", "csharp"}) {
    auto saved = memory.gamemode_get(mode, "room:storage", "counter");
    check(saved && saved->revision == 2 && saved->value == 2, "storage committed two revisions");
    check(!memory.gamemode_get(mode, "room:other", "counter"), "room scope isolated");
  }
  check(!memory.gamemode_get("other", "room:storage", "counter"), "mode scope isolated");

  if (failures) return 1;
  std::cout << "gamemodes: JS and C# admission, dispatch and failure bounds passed\n";
  return 0;
}
