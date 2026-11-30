#pragma once
#include "world.hpp"

#include <cstdint>
#include <map>
#include <mutex>
#include <optional>
#include <span>
#include <string>
#include <tuple>
#include <vector>

struct sqlite3;

namespace vita {
struct Migration {
  std::int64_t version;
  const char* description;
  const char* sql;
};

struct GamemodeValue {
  Json value;
  std::int64_t revision;
};

// SQLite session and gamemode storage in one file. An empty path selects transient memory mode.
class Storage {
 public:
  explicit Storage(std::string path = {});
  ~Storage();
  Storage(const Storage&) = delete;
  Storage& operator=(const Storage&) = delete;
  const char* kind() const { return db_ ? "sqlite" : "memory"; }
  bool ready() const;
  // Applies pending versioned migrations in one transaction and returns the
  // versions applied now.
  std::vector<std::int64_t> initialize() const;
  std::uint64_t reconcile_orphans() const;
  void connected(const std::string& id, const std::string& room, const std::string& name) const;
  void disconnected(const Player& player, const std::string& reason) const;
  // A mode owns keys within a scope (for example, a room). Revision 0 means
  // "create only"; later revisions are compare-and-swap tokens. A conflict
  // returns nullopt and never overwrites another writer's value.
  std::optional<GamemodeValue> gamemode_get(const std::string& mode, const std::string& scope,
                                           const std::string& key) const;
  std::optional<std::int64_t> gamemode_put(const std::string& mode, const std::string& scope,
                                          const std::string& key, const Json& value,
                                          std::int64_t expected_revision) const;
  static std::span<const Migration> migrations();

 private:
  std::string path_;
  sqlite3* db_ = nullptr;
  using GamemodeKey = std::tuple<std::string, std::string, std::string>;
  mutable std::mutex mutex_;
  mutable std::map<GamemodeKey, GamemodeValue> gamemode_memory_;
};
}  // namespace vita
