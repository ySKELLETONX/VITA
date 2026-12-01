#pragma once
// Limits by origin address, and counters for /v1/metrics. I/O thread only.
#include <algorithm>
#include <chrono>
#include <cstdint>
#include <map>
#include <memory>
#include <string>
#include <utility>
#include <vector>

namespace vita {
inline bool loopback(const std::string& ip) { return ip == "::1" || ip.rfind("127.", 0) == 0; }

class OriginLimits {
 public:
  using Time = std::chrono::steady_clock::time_point;
  static constexpr int max_failures = 10;  // wrong tokens per minute before an address is refused
  void configure(std::size_t connections, std::size_t joins, bool limit_loopback) {
    max_connections_ = connections, max_joins_ = joins, limit_loopback_ = limit_loopback;
  }
  // A place for one websocket from this address, held until released; null when over a limit.
  std::shared_ptr<void> enter(const std::string& ip, Time now) {
    if (exempt(ip)) return std::make_shared<int>(0);
    prune(now);
    auto& o = origins_[ip];
    renew(o, now);
    if (o.failures >= max_failures || (max_connections_ && o.open >= max_connections_) || (max_joins_ && o.joins >= max_joins_)) return nullptr;
    ++o.open, ++o.joins;
    auto alive = alive_;
    return std::shared_ptr<void>(static_cast<void*>(this), [this, ip, alive](void*) {
      if (!*alive) return;
      if (auto it = origins_.find(ip); it != origins_.end() && it->second.open) --it->second.open;
    });
  }
  void failed(const std::string& ip, Time now) {
    if (exempt(ip)) return;
    auto& o = origins_[ip];
    renew(o, now);
    ++o.failures;
  }
  bool blocked(const std::string& ip, Time now) {
    auto it = origins_.find(ip);
    if (exempt(ip) || it == origins_.end()) return false;
    renew(it->second, now);
    return it->second.failures >= max_failures;
  }
  ~OriginLimits() { *alive_ = false; }

 private:
  struct Origin { std::size_t open = 0, joins = 0; int failures = 0; Time window{}; };
  bool exempt(const std::string& ip) const { return ip.empty() || (!limit_loopback_ && loopback(ip)); }
  static void renew(Origin& o, Time now) {
    if (now - o.window >= std::chrono::minutes(1)) o.window = now, o.joins = 0, o.failures = 0;
  }
  void prune(Time now) {
    if (origins_.size() < 4096) return;
    for (auto it = origins_.begin(); it != origins_.end();)
      it = !it->second.open && now - it->second.window > std::chrono::minutes(1) ? origins_.erase(it) : std::next(it);
  }
  std::map<std::string, Origin> origins_;
  std::size_t max_connections_ = 16, max_joins_ = 40;
  bool limit_loopback_ = false;
  std::shared_ptr<bool> alive_ = std::make_shared<bool>(true);
};

struct Metrics {
  std::uint64_t messages_in = 0, messages_out = 0, bytes_in = 0, bytes_out = 0, joins = 0, ticks = 0, slow_ticks = 0, backups = 0;
  double tick_seconds = 0, tick_max = 0;
  std::map<std::string, std::uint64_t> refusals;
  void tick(std::chrono::steady_clock::duration took) {
    const double s = std::chrono::duration<double>(took).count();
    ++ticks, tick_seconds += s, tick_max = std::max(tick_max, s);
    if (s > 0.05) ++slow_ticks;
  }
  // Codes are fixed words of the server, never text from a client.
  void refused(const std::string& code) {
    if (refusals.size() < 64 || refusals.count(code)) ++refusals[code];
  }
  std::string text(const std::vector<std::pair<std::string, std::uint64_t>>& gauges) const {
    std::string out;
    auto line = [&](const std::string& name, const char* type, const std::string& value) {
      out += "# TYPE " + name + " " + type + "\n" + name + " " + value + "\n";
    };
    for (const auto& [name, value] : gauges) line(name, "gauge", std::to_string(value));
    for (const auto& [name, value] : std::vector<std::pair<std::string, std::uint64_t>>{
             {"vita_messages_in_total", messages_in}, {"vita_messages_out_total", messages_out}, {"vita_bytes_in_total", bytes_in},
             {"vita_bytes_out_total", bytes_out}, {"vita_joins_total", joins}, {"vita_ticks_total", ticks},
             {"vita_slow_ticks_total", slow_ticks}, {"vita_backups_total", backups}})
      line(name, "counter", std::to_string(value));
    line("vita_tick_seconds_total", "counter", std::to_string(tick_seconds));
    line("vita_tick_seconds_max", "gauge", std::to_string(tick_max));
    out += "# TYPE vita_session_ends_total counter\n";
    for (const auto& [code, n] : refusals) out += "vita_session_ends_total{code=\"" + code + "\"} " + std::to_string(n) + "\n";
    return out;
  }
};
}  // namespace vita
