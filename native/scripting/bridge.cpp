#include "bridge.hpp"


#include <algorithm>
#include <cctype>
#include <functional>
#include <mutex>
#include <nlohmann/json.hpp>
#include <thread>
#include <utility>

#ifdef _WIN32
#include "win_process.hpp"
#else
#include <cerrno>
#include <csignal>
#include <pthread.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>
#endif

namespace vita::scripting {
namespace {
constexpr std::size_t kMaxLine = 4096;

bool take_single_line(std::string& output) {
    if (output.size() > kMaxLine || output.empty() || output.back() != '\n' ||
        output.find('\n') != output.size()-1) return false;
    output.pop_back();
    if (!output.empty() && output.back() == '\r') output.pop_back();
    return output.find('\r') == std::string::npos;
}

std::string quote_json(const std::string& s) {
    const char* hex = "0123456789abcdef";
    std::string out = "\"";
    for (unsigned char c : s) {
        if (c == '"' || c == '\\') { out += '\\'; out += char(c); }
        else if (c < 0x20) {
            out += "\\u00"; out += hex[c >> 4]; out += hex[c & 15];
        } else out += char(c);
    }
    return out + '"';
}

// Deliberately small parser for the flat, exact worker response schema. It
// rejects duplicate/unknown keys, trailing data, malformed escapes and UTF-8.
class Parser {
public:
    explicit Parser(const std::string& s, int expected_version) : s_(s), expected_version_(expected_version) {}
    bool parse(Decision& out) {
        ws(); if (!take('{')) return false;
        bool version = false, allow = false, reason = false;
        bool after_comma = false;
        for (;;) {
            ws(); if (take('}')) { if (after_comma) return false; break; }
            after_comma = false;
            std::string key;
            if (!string(key)) return false;
            ws(); if (!take(':')) return false;
            ws();
            if (key == "bridge_version" && !version) {
                if (!take(char('0' + expected_version_))) return false;
                version = true;
            } else if (key == "allow" && !allow) {
                if (literal("true")) out.allow = true;
                else if (literal("false")) out.allow = false;
                else return false;
                allow = true;
            } else if (key == "reason" && !reason) {
                if (!string(out.reason)) return false;
                reason = true;
            } else return false;
            ws(); if (take('}')) break;
            if (!take(',')) return false;
            after_comma = true;
        }
        ws();
        if (!(version && allow && reason && pos_ == s_.size()
              && out.reason.size() <= 128 && (out.allow ? out.reason.empty() : !out.reason.empty()))) return false;
        for (unsigned char c : out.reason)
            if (!(std::isalnum(c) || c == '_')) return false;
        return true;
    }
    bool parse_event(std::vector<std::string>& logs, std::vector<EventResult::Message>& messages) {
        ws(); if (!take('{')) return false;
        bool version = false, decision = false, reject = false, seen_logs = false, seen_messages = false;
        bool after_comma = false;
        for (;;) {
            ws(); if (take('}')) { if (after_comma) return false; break; }
            after_comma = false;
            std::string key;
            if (!string(key)) return false;
            ws(); if (!take(':')) return false;
            ws();
            if (key == "bridge_version" && !version) {
                if (!take(char('0' + expected_version_))) return false;
                version = true;
            } else if (key == "decision" && !decision) {
                std::string value;
                if (!string(value) || value != "allow") return false;
                decision = true;
            } else if (key == "reject_code" && !reject) {
                std::string value;
                if (!string(value) || !value.empty()) return false;
                reject = true;
            } else if (key == "logs" && !seen_logs) {
                if (!take('[')) return false;
                ws();
                if (!take(']')) {
                    for (;;) {
                        if (logs.size() == 8) return false;
                        std::string value;
                        if (!string(value) || value.size() > 256 ||
                            value.find_first_of("\r\n\0", 0, 3) != std::string::npos) return false;
                        logs.push_back(std::move(value));
                        ws(); if (take(']')) break;
                        if (!take(',')) return false;
                        ws();
                        if (pos_ < s_.size() && s_[pos_] == ']') return false;
                    }
                }
                seen_logs = true;
            } else if (key == "messages" && !seen_messages) {
                if (!take('[')) return false;
                ws();
                if (!take(']')) {
                    for (;;) {
                        if (messages.size() == 8 || !take('{')) return false;
                        EventResult::Message message;
                        bool player = false, body = false, trailing = false;
                        for (;;) {
                            ws(); if (take('}')) { if (trailing) return false; break; }
                            trailing = false;
                            std::string field;
                            if (!string(field)) return false;
                            ws(); if (!take(':')) return false;
                            ws();
                            if (field == "player_id" && !player) { if (!string(message.player_id)) return false; player = true; }
                            else if (field == "text" && !body) { if (!string(message.text)) return false; body = true; }
                            else return false;
                            ws(); if (take('}')) break;
                            if (!take(',')) return false;
                            trailing = true;
                        }
                        if (!player || !body || !valid_message(message)) return false;
                        messages.push_back(std::move(message));
                        ws(); if (take(']')) break;
                        if (!take(',')) return false;
                        ws(); if (pos_ < s_.size() && s_[pos_] == ']') return false;
                    }
                }
                seen_messages = true;
            } else return false;
            ws(); if (take('}')) break;
            if (!take(',')) return false;
            after_comma = true;
        }
        ws(); return version && decision && reject && seen_logs && pos_ == s_.size();
    }
private:
    static bool valid_message(const EventResult::Message& message) {
        const auto& id = message.player_id;
        if (id.size() != 36 || id[8] != '-' || id[13] != '-' || id[18] != '-' || id[23] != '-' ||
            message.text.empty() || message.text.size() > 256) return false;
        for (std::size_t i = 0; i < id.size(); ++i)
            if (i != 8 && i != 13 && i != 18 && i != 23 && !std::isxdigit(static_cast<unsigned char>(id[i]))) return false;
        for (unsigned char c : message.text) if (c < 0x20 || c == 0x7f) return false;
        return valid_utf8(message.text);
    }
    static bool valid_utf8(const std::string& s) {
        for (std::size_t i = 0; i < s.size();) {
            const auto c = static_cast<unsigned char>(s[i]);
            std::uint32_t cp = 0; std::size_t n = 0;
            if (c < 0x80) { cp = c; n = 1; }
            else if (c >= 0xc2 && c <= 0xdf) { cp = c & 31; n = 2; }
            else if (c >= 0xe0 && c <= 0xef) { cp = c & 15; n = 3; }
            else if (c >= 0xf0 && c <= 0xf4) { cp = c & 7; n = 4; }
            else return false;
            if (i + n > s.size()) return false;
            for (std::size_t j = 1; j < n; ++j) {
                const auto d = static_cast<unsigned char>(s[i+j]);
                if ((d & 0xc0) != 0x80) return false;
                cp = (cp << 6) | (d & 63);
            }
            if ((n == 3 && cp < 0x800) || (n == 4 && cp < 0x10000) || cp > 0x10ffff ||
                (cp >= 0xd800 && cp <= 0xdfff) || (cp >= 0x7f && cp <= 0x9f)) return false;
            i += n;
        }
        return true;
    }
    void ws() { while (pos_ < s_.size() && (s_[pos_] == ' ' || s_[pos_] == '\t')) ++pos_; }
    bool take(char c) { if (pos_ < s_.size() && s_[pos_] == c) { ++pos_; return true; } return false; }
    bool literal(const char* p) {
        auto start = pos_;
        while (*p && take(*p)) ++p;
        if (*p) { pos_ = start; return false; }
        return true;
    }
    bool string(std::string& out) {
        if (!take('"')) return false;
        while (pos_ < s_.size()) {
            unsigned char c = static_cast<unsigned char>(s_[pos_++]);
            if (c == '"') return true;
            if (c < 0x20) return false;
            if (c != '\\') { out += char(c); continue; }
            if (pos_ == s_.size()) return false;
            char e = s_[pos_++];
            if (e == '"' || e == '\\' || e == '/') out += e;
            else if (e == 'n') out += '\n';
            else if (e == 'r') out += '\r';
            else if (e == 't') out += '\t';
            else if (e == 'b') out += '\b';
            else if (e == 'f') out += '\f';
            else if (e == 'u') {
                if (pos_ + 4 > s_.size() || s_.substr(pos_, 2) != "00") return false;
                int hi = digit(s_[pos_+2]), lo = digit(s_[pos_+3]);
                if (hi < 0 || lo < 0 || (hi*16+lo) >= 0x80) return false;
                out += char(hi*16+lo); pos_ += 4;
            } else return false;
        }
        return false;
    }
    static int digit(char c) {
        if (c >= '0' && c <= '9') return c-'0';
        if (c >= 'a' && c <= 'f') return c-'a'+10;
        if (c >= 'A' && c <= 'F') return c-'A'+10;
        return -1;
    }
    const std::string& s_;
    int expected_version_;
    std::size_t pos_ = 0;
};

// Version 2 permits bounded storage RPC frames before the ordinary final
// response. The host supplies the room; a worker can only choose a key.
class Frames {
public:
    Frames(std::string room, const StorageCall& storage, std::string& output)
        : room_(std::move(room)), storage_(storage), output_(output) {}
    bool feed(const char* bytes, std::size_t count, const std::function<bool(const std::string&)>& write) {
        for (std::size_t i = 0; i < count; ++i) {
            if (finished_) { error_ = "extra worker output"; return false; }
            if (bytes[i] != '\n') {
                if (line_.size() == 20000) { error_ = "worker frame too large"; return false; }
                line_ += bytes[i]; continue;
            }
            if (!process(write)) return false;
            line_.clear();
        }
        return true;
    }
    bool finish() {
        if (!line_.empty() || !finished_) { error_ = "invalid response framing"; return false; }
        return true;
    }
    const std::string& error() const { return error_; }
    bool finished() const { return finished_; }
private:
    bool process(const std::function<bool(const std::string&)>& write) {
        if (line_.empty() || line_.back() == '\r') { error_ = "invalid worker frame"; return false; }
        nlohmann::json frame;
        try { frame = nlohmann::json::parse(line_); }
        catch (...) { error_ = "invalid worker frame"; return false; }
        if (!frame.is_object() || !frame.contains("bridge_version") ||
            !frame.at("bridge_version").is_number_integer() || frame.at("bridge_version") != 2) {
            error_ = "invalid worker version"; return false;
        }
        if (!frame.contains("kind")) {
            if (line_.size() + 1 > kMaxLine) { error_ = "final response too large"; return false; }
            output_ = line_ + '\n'; finished_ = true; return true;
        }
        if (++calls_ > 16) { error_ = "too many storage calls"; return false; }
        try {
            const auto kind = frame.at("kind").get<std::string>();
            const bool get = kind == "storage_get", put = kind == "storage_put";
            if ((!get && !put) || frame.size() != (get ? 3u : 5u) ||
                !frame.at("key").is_string()) throw std::invalid_argument("invalid storage frame");
            auto key = frame.at("key").get<std::string>();
            std::string value = "null"; std::int64_t expected = 0;
            if (put) {
                if (!frame.at("expected_revision").is_number_integer()) throw std::invalid_argument("invalid revision");
                expected = frame.at("expected_revision").get<std::int64_t>();
                if (expected < 0 || expected >= ((std::int64_t{1} << 53) - 1))
                    throw std::invalid_argument("invalid revision");
                value = frame.at("value").dump();
            }
            auto reply = storage_(room_, get ? "get" : "put", key, value, expected);
            if (reply.revision < 0 || reply.revision > ((std::int64_t{1} << 53) - 1))
                throw std::invalid_argument("revision outside bridge range");
            nlohmann::json response = {{"bridge_version", 2}, {"kind", "storage_result"},
                {"found", reply.found}, {"revision", reply.revision},
                {"value", nlohmann::json::parse(reply.json)}};
            auto line = response.dump() + '\n';
            if (line.size() > 20000 || !write(line)) { error_ = "storage reply failed"; return false; }
        } catch (...) {
            if (!write("{\"bridge_version\":2,\"kind\":\"storage_error\"}\n")) {
                error_ = "storage reply failed"; return false;
            }
        }
        return true;
    }
    std::string room_, line_, error_;
    const StorageCall& storage_;
    std::string& output_;
    unsigned calls_ = 0;
    bool finished_ = false;
};

// Stderr is inherited by the worker; stdout is reserved for the protocol.
// A reader runs while the parent waits, preventing a full pipe from blocking
// process termination. Output above the cap is drained, then rejected.
#ifdef _WIN32
bool run(const std::vector<std::string>& argv, const std::string& request,
         std::chrono::milliseconds timeout, std::string& output, std::string& error,
         const std::string& room, const StorageCall& storage) {
    win::Child child;
    std::mutex input;
    if (!child.start(argv)) { error = "worker start failed"; return false; }
    std::string frame_error;
    Frames frames(room, storage, output);
    auto write_reply = [&](const std::string& line) {
        std::lock_guard lock(input);
        std::size_t sent = 0;
        while (sent < line.size()) {
            DWORD n = 0;
            if (!child.input || !WriteFile(child.input, line.data() + sent, static_cast<DWORD>(line.size() - sent), &n, nullptr) || !n)
                return false;
            sent += n;
        }
        return true;
    };
    std::thread reader([&] {
        char buf[1024]; DWORD n;
        while (ReadFile(child.output, buf, sizeof(buf), &n, nullptr) && n) {
            if (storage) {
                if (frame_error.empty() && !frames.feed(buf, n, write_reply)) frame_error = frames.error();
                if (frames.finished()) {
                    // Node cannot end here while its read of the input is pending.
                    std::lock_guard lock(input);
                    child.close_input();
                }
            } else if (output.size() <= kMaxLine)
                output.append(buf, std::min<std::size_t>(n, kMaxLine+1-output.size()));
        }
        if (storage && frame_error.empty() && !frames.finish()) frame_error = frames.error();
    });
    bool sent = write_reply(request);
    if (!storage) child.close_input();
    DWORD wait = WaitForSingleObject(child.process, static_cast<DWORD>(timeout.count()));
    if (wait != WAIT_OBJECT_0) child.terminate();
    WaitForSingleObject(child.process, INFINITE);
    DWORD code = 1; GetExitCodeProcess(child.process, &code);
    // A descendant holding the pipe open must not keep the reader waiting.
    child.terminate();
    reader.join();
    if (!sent) error = "worker input failed";
    else if (wait != WAIT_OBJECT_0) error = "worker timeout";
    else if (code != 0) error = "worker exited with failure";
    else if (!frame_error.empty()) error = frame_error;
    return error.empty();
}
#else
bool write_pipe(int fd, const std::string& data) {
    // A worker may exit between requesting storage and receiving its reply.
    // Block SIGPIPE on this thread so EPIPE cannot terminate the server.
    sigset_t blocked, previous, pending;
    sigemptyset(&blocked); sigaddset(&blocked, SIGPIPE);
    pthread_sigmask(SIG_BLOCK, &blocked, &previous);
    sigpending(&pending);
    const bool already_pending = sigismember(&pending, SIGPIPE);
    std::size_t sent = 0;
    bool ok = true, broken = false;
    while (sent < data.size()) {
        auto n = write(fd, data.data() + sent, data.size() - sent);
        if (n > 0) { sent += static_cast<std::size_t>(n); continue; }
        if (n < 0 && errno == EINTR) continue;
        broken = n < 0 && errno == EPIPE;
        ok = false; break;
    }
    if (broken && !already_pending) {
        timespec zero{0, 0};
        sigtimedwait(&blocked, nullptr, &zero);
    }
    pthread_sigmask(SIG_SETMASK, &previous, nullptr);
    return ok;
}
bool run(const std::vector<std::string>& argv, const std::string& request,
         std::chrono::milliseconds timeout, std::string& output, std::string& error,
         const std::string& room, const StorageCall& storage) {
    int in[2], out[2];
    if (pipe(in) || pipe(out)) { error = "pipe creation failed"; return false; }
    pid_t pid = fork();
    if (pid < 0) { error = "fork failed"; return false; }
    if (pid == 0) {
        dup2(in[0], STDIN_FILENO); dup2(out[1], STDOUT_FILENO);
        close(in[0]); close(in[1]); close(out[0]); close(out[1]);
        std::vector<char*> args; for (const auto& a : argv) args.push_back(const_cast<char*>(a.c_str()));
        args.push_back(nullptr); execvp(args[0], args.data()); _exit(127);
    }
    close(in[0]); close(out[1]);
    std::string frame_error;
    Frames frames(room, storage, output);
    auto write_reply = [&](const std::string& line) {
        return write_pipe(in[1], line);
    };
    std::thread reader([&] {
        char buf[1024]; ssize_t n;
        while ((n = read(out[0], buf, sizeof(buf))) > 0) {
            if (storage) {
                if (frame_error.empty() && !frames.feed(buf, static_cast<std::size_t>(n), write_reply))
                    frame_error = frames.error();
            } else if (output.size() <= kMaxLine)
                output.append(buf, std::min<std::size_t>(n, kMaxLine+1-output.size()));
        }
        if (storage && frame_error.empty() && !frames.finish()) frame_error = frames.error();
    });
    // This write is at most PIPE_BUF on common platforms; SIGPIPE is avoided
    // by keeping one read descriptor open until after the write.
    bool sent = write_reply(request);
    if (!storage) close(in[1]);
    int status = 0; auto deadline = std::chrono::steady_clock::now() + timeout;
    bool done = false;
    while (std::chrono::steady_clock::now() < deadline) {
        pid_t ret = waitpid(pid, &status, WNOHANG);
        if (ret == pid) { done = true; break; }
        std::this_thread::sleep_for(std::chrono::milliseconds(2));
    }
    if (!done) { kill(pid, SIGKILL); waitpid(pid, &status, 0); }
    reader.join(); if (storage) close(in[1]); close(out[0]);
    if (!sent) error = "worker input failed";
    else if (!done) error = "worker timeout";
    else if (!WIFEXITED(status) || WEXITSTATUS(status) != 0) error = "worker exited with failure";
    else if (!frame_error.empty()) error = frame_error;
    return error.empty();
}
#endif
} // namespace

Bridge::Bridge(std::vector<std::string> argv, std::chrono::milliseconds timeout, StorageCall storage)
    : argv_(std::move(argv)), timeout_(timeout), storage_(std::move(storage)) {}

Result Bridge::admit(const Admission& input) const {
    Result result;
    if (argv_.empty() || argv_[0].empty() || timeout_.count() < 1 ||
        input.room.size() > 32 || input.name.size() > 96 || input.visible_players > 32) {
        result.error = "invalid host input"; return result;
    }
    const int version = storage_ ? 2 : 1;
    std::string request = "{\"bridge_version\":" + std::to_string(version) + ",\"event\":\"pre_join\",\"room\":" + quote_json(input.room)
        + ",\"name\":" + quote_json(input.name) + ",\"visible_players\":"
        + std::to_string(input.visible_players) + "}\n";
    if (request.size() > kMaxLine) { result.error = "request too large"; return result; }
    std::string output;
    if (!run(argv_, request, timeout_, output, result.error, input.room, storage_)) return result;
    if (!take_single_line(output)) {
        result.error = "invalid response framing"; return result;
    }
    if (!Parser(output, version).parse(result.decision)) result.error = "invalid response schema";
    return result;
}

EventResult Bridge::dispatch(const Event& input) const {
    EventResult result;
    if (argv_.empty() || argv_[0].empty() || timeout_.count() < 1 ||
        input.room.empty() || input.room.size() > 32 || input.player_id.size() != 36 ||
        input.player_name.empty() || input.player_name.size() > 96 ||
        input.tick > ((std::uint64_t{1} << 53) - 1) ||
        input.respawn_seq > ((std::uint64_t{1} << 53) - 1) ||
        input.room_count > 256 || input.room_capacity == 0 || input.room_capacity > 256) {
        result.error = "invalid host event"; return result;
    }
    const char* type = input.type == Event::Type::player_joined ? "player_joined" :
                       input.type == Event::Type::player_left ? "player_left" : "respawn";
    const int version = storage_ ? 2 : 1;
    auto request = std::string{"{\"bridge_version\":"} + std::to_string(version) + ",\"event\":{\"type\":" + quote_json(type)
        + ",\"room\":" + quote_json(input.room) + ",\"player_id\":" + quote_json(input.player_id)
        + ",\"player_name\":" + quote_json(input.player_name)
        + ",\"room_count\":" + std::to_string(input.room_count)
        + ",\"room_capacity\":" + std::to_string(input.room_capacity)
        + ",\"leave_reason\":" + quote_json(input.leave_reason)
        + ",\"tick\":" + std::to_string(input.tick)
        + ",\"respawn_seq\":" + std::to_string(input.respawn_seq)
        + ",\"spawn_epoch\":" + std::to_string(input.spawn_epoch) + "}}\n";
    if (request.size() > kMaxLine) { result.error = "request too large"; return result; }
    std::string output;
    if (!run(argv_, request, timeout_, output, result.error, input.room, storage_)) return result;
    if (!take_single_line(output)) {
        result.error = "invalid response framing"; return result;
    }
    if (!Parser(output, version).parse_event(result.logs, result.messages)) {
        result.logs.clear(); result.messages.clear(); result.error = "invalid response schema";
    }
    return result;
}
} // namespace vita::scripting
