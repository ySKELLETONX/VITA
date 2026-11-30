#pragma once
// Long-lived script host: one process for the server's lifetime, exchanging
// newline-delimited JSON on stdin/stdout. Restarted with backoff if it exits.
#include <condition_variable>
#include <cstdint>
#include <deque>
#include <functional>
#include <mutex>
#include <string>
#include <thread>
#include <vector>

namespace vita::scripting {
class HostProcess {
 public:
  static constexpr std::size_t max_line = 65536, max_queue = 2048;
  // Both callbacks run on the host's own threads; generation increases per start.
  using OnLine = std::function<void(std::uint64_t generation, std::string line)>;
  using OnState = std::function<void(std::uint64_t generation, bool running)>;
  HostProcess(std::vector<std::string> argv, OnLine on_line, OnState on_state);
  ~HostProcess();
  HostProcess(const HostProcess&) = delete;
  HostProcess& operator=(const HostProcess&) = delete;
  void start();
  void stop();
  // Never blocks on the child; false when it is down or not keeping up.
  bool send(std::uint64_t generation, std::string line);

 private:
  void supervise();
  bool run_once(std::uint64_t generation);
  std::vector<std::string> argv_;
  OnLine on_line_;
  OnState on_state_;
  std::thread thread_;
  std::mutex mutex_;
  std::condition_variable wake_;
  std::deque<std::string> queue_;
  std::uint64_t generation_ = 0;
  bool running_ = false, stopping_ = false, overflow_ = false, ended_ = false;
};
}  // namespace vita::scripting
