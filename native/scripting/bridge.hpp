#pragma once

#include <chrono>
#include <cstdint>
#include <functional>
#include <string>
#include <vector>

namespace vita::scripting {

// Pre-join data is server-owned. Never place tokens or client-supplied paths here.
struct Admission {
    std::string room;
    std::string name;
    std::uint32_t visible_players = 0;
};

struct Decision {
    bool allow = false; // Fail closed on process, framing, or schema errors.
    std::string reason;
};

struct Result {
    Decision decision;
    std::string error; // Host diagnostic; never send this string to a client.
    bool ok() const { return error.empty(); }
};

// Maps from WorldEvent without exposing simulation coordinates. Pre-join remains
// the separate Admission hook above.
struct Event {
    enum class Type { player_joined, player_left, respawn } type;
    std::string room, player_id, player_name, leave_reason;
    std::uint64_t tick = 0, respawn_seq = 0;
    std::uint32_t spawn_epoch = 0;
    std::uint32_t room_count = 0, room_capacity = 32;
};

struct EventResult {
    struct Message { std::string player_id, text; };
    std::vector<std::string> logs;
    std::vector<Message> messages;
    std::string error;
    bool ok() const { return error.empty(); }
};

// Supplied by the server. Room and mode are selected by the host, never by a
// worker frame. found=false means missing data or a compare-and-swap conflict.
struct StorageReply { bool found = false; std::string json = "null"; std::int64_t revision = 0; };
using StorageCall = std::function<StorageReply(const std::string& room, const std::string& operation,
    const std::string& key, const std::string& json, std::int64_t expected_revision)>;

// argv is an executable plus fixed arguments, never a shell command. A fresh
// worker handles one request, so scripts cannot retain authoritative state.
class Bridge {
public:
    explicit Bridge(std::vector<std::string> argv,
                    std::chrono::milliseconds timeout = std::chrono::milliseconds(2000),
                    StorageCall storage = {});
    Result admit(const Admission& input) const;
    EventResult dispatch(const Event& input) const;

private:
    std::vector<std::string> argv_;
    std::chrono::milliseconds timeout_;
    StorageCall storage_;
};
} // namespace vita::scripting
