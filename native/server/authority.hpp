#pragma once
// Plausibility checks for client-reported engine poses. The server does not
// simulate the game: this bounds how far a player can claim to move and which
// discrete jumps are allowed. It cannot prove where the game really put them.
#include <algorithm>
#include <chrono>
#include <cmath>
#include <optional>

namespace vita {
enum class PosePolicy { off, report, enforce };

template <class Pose>
class PoseAuthority {
 public:
  using Clock = std::chrono::steady_clock;
  struct Verdict { bool plausible = true; double distance = 0, allowed = 0; };
  static constexpr double slack = 10.0, grant_radius = 100.0;

  // A jump the server itself ordered (spawn, respawn, teleport command).
  void grant(const Pose& target, Clock::time_point now, std::chrono::seconds window = std::chrono::seconds(60)) {
    grant_ = Point{target.x, target.y, target.z};
    grant_until_ = now + window;
  }
  Verdict check(const Pose& pose, Clock::time_point now, double max_speed) {
    if (grant_ && anchor_ && now > grant_until_) grant_.reset();
    if (grant_ && distance(pose, *grant_) <= grant_radius) {
      grant_.reset();
      accept(pose, now, cap(max_speed));
      return {};
    }
    if (!anchor_) {
      if (grant_) return {false, distance(pose, *grant_), grant_radius};
      accept(pose, now, cap(max_speed));
      return {};
    }
    const double elapsed = std::chrono::duration<double>(now - at_).count();
    const double budget = std::min(cap(max_speed), budget_ + elapsed * max_speed);
    const double moved = distance(pose, *anchor_);
    budget_ = budget;
    at_ = now;
    if (moved > budget) return {false, moved, budget};
    accept(pose, now, budget - moved);
    return {};
  }
  // Accept a reported pose anyway (report-only policy).
  void rebase(const Pose& pose, Clock::time_point now, double max_speed) { accept(pose, now, cap(max_speed)); }

 private:
  static double cap(double speed) { return speed * 2 + slack; }
  struct Point { double x = 0, y = 0, z = 0; };
  static double distance(const Pose& a, const Point& b) { return std::hypot(a.x - b.x, a.y - b.y, a.z - b.z); }
  void accept(const Pose& p, Clock::time_point now, double budget) {
    anchor_ = Point{p.x, p.y, p.z};
    at_ = now;
    budget_ = budget;
  }
  std::optional<Point> anchor_, grant_;
  Clock::time_point at_{}, grant_until_{};
  double budget_ = 0;
};
}  // namespace vita
