#include "host_process.hpp"

#include <algorithm>
#include <chrono>
#include <iostream>

#ifdef _WIN32
#include "win_process.hpp"
#else
#include <cerrno>
#include <csignal>
#include <fcntl.h>
#include <poll.h>
#include <sys/wait.h>
#include <unistd.h>
#endif

namespace vita::scripting {
using namespace std::chrono_literals;

HostProcess::HostProcess(std::vector<std::string> argv, OnLine on_line, OnState on_state)
    : argv_(std::move(argv)), on_line_(std::move(on_line)), on_state_(std::move(on_state)) {}
HostProcess::~HostProcess() { stop(); }

void HostProcess::start() { thread_ = std::thread([this] { supervise(); }); }

void HostProcess::stop() {
  {
    std::lock_guard lock(mutex_);
    stopping_ = true;
  }
  wake_.notify_all();
  if (thread_.joinable()) thread_.join();
}

bool HostProcess::send(std::uint64_t generation, std::string line) {
  {
    std::lock_guard lock(mutex_);
    if (!running_ || generation != generation_ || overflow_) return false;
    if (queue_.size() >= max_queue) overflow_ = true;
    else queue_.push_back(std::move(line) + '\n');
  }
  wake_.notify_all();
  return true;
}

void HostProcess::supervise() {
  auto backoff = 500ms;
  for (;;) {
    std::uint64_t generation = 0;
    {
      std::lock_guard lock(mutex_);
      if (stopping_) return;
      generation = ++generation_;
      queue_.clear();
      overflow_ = ended_ = false;
    }
    const auto began = std::chrono::steady_clock::now();
    run_once(generation);
    std::unique_lock lock(mutex_);
    if (stopping_) return;
    if (std::chrono::steady_clock::now() - began > 30s) backoff = 500ms;
    std::cerr << "script host exited; restarting\n";
    wake_.wait_for(lock, backoff, [this] { return stopping_; });
    backoff = std::min<std::chrono::milliseconds>(backoff * 2, 30000ms);
  }
}

#ifdef _WIN32
bool HostProcess::run_once(std::uint64_t generation) {
  win::Child child;
  if (!child.start(argv_)) {
    std::cerr << "script host could not be started\n";
    return false;
  }
  {
    std::lock_guard lock(mutex_);
    running_ = true;
  }
  on_state_(generation, true);

  std::thread reader([&] {
    std::string line;
    char buf[4096];
    bool too_large = false;
    DWORD n = 0;
    while (!too_large && ReadFile(child.output, buf, sizeof buf, &n, nullptr) && n) {
      for (DWORD i = 0; i < n && !too_large; ++i) {
        if (buf[i] == '\n') {
          if (!line.empty() && line.back() == '\r') line.pop_back();
          on_line_(generation, std::move(line));
          line.clear();
        } else if (line.size() >= max_line) {
          too_large = true;
        } else {
          line += buf[i];
        }
      }
      if (too_large) std::cerr << "script host frame too large; terminating it\n";
    }
    {
      std::lock_guard lock(mutex_);
      ended_ = true;
    }
    wake_.notify_all();
  });

  // Anonymous pipes have no non-blocking write here, so a thread writes and this one
  // watches: a host that stops reading is ended, which releases the writer.
  bool writer_done = false;
  std::thread writer([&] {
    for (;;) {
      std::string chunk;
      {
        std::unique_lock lock(mutex_);
        wake_.wait(lock, [&] { return stopping_ || overflow_ || ended_ || !queue_.empty(); });
        if (stopping_ || overflow_ || ended_) break;
        chunk = std::move(queue_.front());
        queue_.pop_front();
      }
      std::size_t sent = 0;
      while (sent < chunk.size()) {
        DWORD n = 0;
        if (!WriteFile(child.input, chunk.data() + sent, static_cast<DWORD>(chunk.size() - sent), &n, nullptr) || !n) break;
        sent += n;
      }
      if (sent < chunk.size()) break;
    }
    {
      std::lock_guard lock(mutex_);
      writer_done = true;
    }
    wake_.notify_all();
  });

  bool force = false;
  {
    std::unique_lock lock(mutex_);
    wake_.wait(lock, [&] { return stopping_ || overflow_ || ended_ || writer_done; });
    if (overflow_) std::cerr << "script host is not reading events; terminating it\n";
    running_ = false;
    force = !stopping_;
    // A clean stop lets the write in progress end; a stuck one is forced.
    if (!force && !wake_.wait_for(lock, 1s, [&] { return writer_done; })) force = true;
  }
  if (force) child.terminate();
  writer.join();
  child.close_input();  // EOF asks the host to stop
  if (WaitForSingleObject(child.process, 3000) != WAIT_OBJECT_0) child.terminate();
  WaitForSingleObject(child.process, INFINITE);
  child.terminate();  // and whatever it left running
  reader.join();
  on_state_(generation, false);
  return true;
}
#else
bool HostProcess::run_once(std::uint64_t generation) {
  int in[2], out[2];
  if (pipe2(in, O_CLOEXEC)) return false;
  if (pipe2(out, O_CLOEXEC)) {
    close(in[0]);
    close(in[1]);
    return false;
  }
  std::vector<char*> args;
  for (const auto& a : argv_) args.push_back(const_cast<char*>(a.c_str()));
  args.push_back(nullptr);
  const int limit = static_cast<int>(std::clamp<long>(sysconf(_SC_OPEN_MAX), 256, 65536));
  const pid_t pid = fork();
  if (pid < 0) {
    for (int fd : {in[0], in[1], out[0], out[1]}) close(fd);
    return false;
  }
  if (pid == 0) {
    dup2(in[0], STDIN_FILENO);
    dup2(out[1], STDOUT_FILENO);
    // A long-lived child must not keep the listening socket or sessions open.
    for (int fd = 3; fd < limit; ++fd) close(fd);
    execvp(args[0], args.data());
    _exit(127);
  }
  close(in[0]);
  close(out[1]);
  fcntl(in[1], F_SETFL, fcntl(in[1], F_GETFL) | O_NONBLOCK);
  {
    std::lock_guard lock(mutex_);
    running_ = true;
  }
  on_state_(generation, true);

  std::thread reader([&] {
    std::string line;
    char buf[4096];
    bool too_large = false;
    for (;;) {
      const auto n = read(out[0], buf, sizeof buf);
      if (n < 0 && errno == EINTR) continue;
      if (n <= 0) break;
      for (ssize_t i = 0; i < n && !too_large; ++i) {
        if (buf[i] == '\n') {
          on_line_(generation, std::move(line));
          line.clear();
        } else if (line.size() >= max_line) {
          too_large = true;
        } else {
          line += buf[i];
        }
      }
      if (too_large) {
        std::cerr << "script host frame too large; terminating it\n";
        break;
      }
    }
    {
      std::lock_guard lock(mutex_);
      ended_ = true;
    }
    wake_.notify_all();
  });

  // SIGPIPE stays blocked on this thread; EPIPE ends the loop instead.
  sigset_t block, pending;
  sigemptyset(&block);
  sigaddset(&block, SIGPIPE);
  pthread_sigmask(SIG_BLOCK, &block, nullptr);
  std::string chunk;
  std::size_t sent = 0;
  for (;;) {
    {
      std::unique_lock lock(mutex_);
      if (sent == chunk.size()) {
        wake_.wait(lock, [&] { return stopping_ || overflow_ || ended_ || !queue_.empty(); });
      }
      if (overflow_) std::cerr << "script host is not reading events; terminating it\n";
      if (stopping_ || ended_ || overflow_) break;
      if (sent == chunk.size()) {
        chunk = std::move(queue_.front());
        queue_.pop_front();
        sent = 0;
      }
    }
    const auto n = write(in[1], chunk.data() + sent, chunk.size() - sent);
    if (n > 0) {
      sent += static_cast<std::size_t>(n);
    } else if (n < 0 && errno == EAGAIN) {
      pollfd p{in[1], POLLOUT, 0};
      poll(&p, 1, 100);
    } else if (!(n < 0 && errno == EINTR)) {
      break;
    }
  }
  bool force = false;
  {
    std::lock_guard lock(mutex_);
    running_ = false;
    force = !stopping_;
  }
  close(in[1]);  // EOF asks the host to stop
  if (force) kill(pid, SIGKILL);
  int status = 0;
  bool reaped = false;
  for (int i = 0; i < 150 && !reaped; ++i) {
    reaped = waitpid(pid, &status, WNOHANG) == pid;
    if (!reaped) std::this_thread::sleep_for(20ms);
  }
  if (!reaped) {
    kill(pid, SIGKILL);
    waitpid(pid, &status, 0);
  }
  reader.join();
  close(out[0]);
  sigpending(&pending);
  if (sigismember(&pending, SIGPIPE)) {
    timespec zero{0, 0};
    sigtimedwait(&block, nullptr, &zero);
  }
  on_state_(generation, false);
  return true;
}
#endif
}  // namespace vita::scripting
