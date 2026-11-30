// C++ diagnostic peer. Does not launch or attach to GTA. Every server message
// goes through vita::client::Roster, the state machine the future game client
// must use, so the contract is exercised over a real network connection.
//
// usage: vita-diagnostic-client [ws://host:port/path] [room] [name]
//          [--duration S] [--respawn-after S] [--ready-after S]
//          [--expect-peers N] [--max-peers N] [--expect-left N]
// VITA_JOIN_TOKEN must hold the server token. The last stdout line is JSON.
#include "roster.hpp"

#include <boost/asio.hpp>
#include <boost/beast.hpp>

#include <chrono>
#include <cmath>
#include <cstdlib>
#include <deque>
#include <iostream>
#include <map>
#include <optional>
#include <set>
#include <stdexcept>
#include <string>

namespace asio = boost::asio;
namespace beast = boost::beast;
namespace websocket = beast::websocket;
using tcp = asio::ip::tcp;
using Clock = std::chrono::steady_clock;
using vita::client::EntityChange;
using vita::client::Json;
using vita::client::Roster;

namespace {
struct Config {
  std::string host = "127.0.0.1", port = "7788", path = "/v1/ws", room = "amigos", name = "Jogador";
  std::optional<double> duration, respawn_after;
  double ready_after = 0;
  std::size_t expect_peers = 0, expect_left = 0;
  std::optional<std::size_t> max_peers;
};

double seconds(const std::string& value, const std::string& flag) {
  double v = std::stod(value);
  if (!(v > 0 && v <= 86400)) throw std::runtime_error(flag + ": use 0 < seconds <= 86400");
  return v;
}
std::size_t count(const std::string& value, const std::string& flag) {
  auto v = std::stoul(value);
  if (v < 1 || v > 256) throw std::runtime_error(flag + ": use 1..256");
  return v;
}

Config parse(int argc, char** argv) {
  Config c;
  int i = 1;
  if (i < argc && argv[i][0] != '-') {
    std::string url = argv[i++];
    if (url.rfind("ws://", 0) != 0) throw std::runtime_error("only ws:// URLs are supported");
    auto rest = url.substr(5);
    auto slash = rest.find('/');
    auto authority = rest.substr(0, slash);
    c.path = slash == std::string::npos ? "/" : rest.substr(slash);
    auto colon = authority.rfind(':');
    c.host = authority.substr(0, colon);
    c.port = colon == std::string::npos ? "80" : authority.substr(colon + 1);
  }
  if (i < argc && argv[i][0] != '-') c.room = argv[i++];
  if (i < argc && argv[i][0] != '-') c.name = argv[i++];
  for (; i < argc; ++i) {
    std::string flag = argv[i];
    if (i + 1 >= argc) throw std::runtime_error("missing value for " + flag);
    std::string value = argv[++i];
    if (flag == "--duration") c.duration = seconds(value, flag);
    else if (flag == "--respawn-after") c.respawn_after = seconds(value, flag);
    else if (flag == "--ready-after") c.ready_after = seconds(value, flag);
    else if (flag == "--expect-peers") c.expect_peers = count(value, flag);
    else if (flag == "--max-peers") c.max_peers = count(value, flag);
    else if (flag == "--expect-left") c.expect_left = count(value, flag);
    else throw std::runtime_error("unknown option: " + flag);
  }
  if (c.respawn_after && c.duration && *c.respawn_after >= *c.duration)
    throw std::runtime_error("--respawn-after must be less than --duration");
  return c;
}

class Client {
 public:
  Client(asio::io_context& io, Config config, std::string token)
      : io_(io), ws_(io), timer_(io), config_(std::move(config)), token_(std::move(token)) {}

  void run() {
    tcp::resolver resolver(io_);
    auto endpoints = resolver.resolve(config_.host, config_.port);
    beast::get_lowest_layer(ws_).connect(*endpoints.begin());
    ws_.handshake(config_.host + ":" + config_.port, config_.path);
    ws_.text(true);
    start_ = Clock::now();
    send({{"type", "join"}, {"version", vita::client::protocol_version}, {"token", token_},
          {"room", config_.room}, {"name", config_.name}});
    std::cout << "VITA: C++ diagnostic client; simulated circular movement, no GTA integration.\n";
    read();
    tick();
    io_.run();
  }

  int finish() {
    auto fail = [](const std::string& why) { std::cerr << why << "\n"; return 1; };
    if (!error_.empty()) return fail(error_);
    if (config_.duration && !duration_reached_) return fail("connection ended before duration");
    if (!roster_.local_id()) return fail("no welcome received");
    if (max_peers_ < config_.expect_peers) return fail("observed fewer peers than expected");
    if (config_.respawn_after && !respawn_confirmed_) return fail("respawn not confirmed");
    std::size_t departures = 0;
    for (auto& [_, n] : departures_) departures += n;
    if (departures < config_.expect_left) return fail("observed fewer departures than expected");
    Json summary = {{"diagnostic_only", true}, {"client", "cpp"}, {"game_adapter", "not_implemented"},
                    {"engine_respawn_verified", false}, {"engine_observed_ready", false},
                    {"ready_sent", ready_sent_}, {"player_id", *roster_.local_id()}, {"max_peers", max_peers_},
                    {"distinct_player_ids", seen_.size()}, {"respawn_confirmed", respawn_confirmed_},
                    {"peer_respawns_observed", peer_respawns_}, {"departures", departures_},
                    {"duration_reached", duration_reached_}};
    std::cout << summary.dump() << "\n";
    return 0;
  }

 private:
  void send(const Json& message) {
    writes_.push_back(message.dump());
    if (writes_.size() == 1) write();
  }
  void write() {
    ws_.async_write(asio::buffer(writes_.front()), [this](beast::error_code ec, std::size_t) {
      if (ec) { stop("write failed: " + ec.message()); return; }
      writes_.pop_front();
      if (!writes_.empty()) write();
      else if (closing_) close();
    });
  }
  void read() {
    ws_.async_read(buffer_, [this](beast::error_code ec, std::size_t) {
      if (ec) { closed_ = true; timer_.cancel(); return; }
      auto text = beast::buffers_to_string(buffer_.data());
      buffer_.consume(buffer_.size());
      on_message(Json::parse(text, nullptr, false));
      if (!closed_) read();
    });
  }
  void on_message(const Json& message) {
    auto result = roster_.apply(message);
    if (!result.ok()) {
      stop(result.error == vita::client::RosterError::server_error ? "server: " + result.detail
                                                                     : "roster error: " + result.detail);
      return;
    }
    if (message.value("type", "") == "welcome" && !welcomed_at_) {
      welcomed_at_ = Clock::now();
      std::cout << "Connected: " << *roster_.local_id() << ", room " << config_.room << "\n";
    }
    for (const auto& change : result.changes) {
      if (change.kind == EntityChange::Kind::spawn) seen_.insert(change.player.id);
      if (change.kind == EntityChange::Kind::respawn && !change.local) ++peer_respawns_;
      if (change.kind == EntityChange::Kind::despawn) ++departures_[change.reason.value_or("omitted_from_snapshot")];
    }
    if (message.value("type", "") == "snapshot") {
      auto peers = roster_.players().size();
      max_peers_ = std::max(max_peers_, peers);
      if (config_.max_peers && peers > *config_.max_peers) stop("room isolation violated");
      if (respawn_seq_ && !respawn_confirmed_) {
        auto& me = roster_.players().at(*roster_.local_id());
        if (me.respawn_seq == *respawn_seq_) {
          if (me.x != 0 || me.y != 0 || me.spawn_epoch < 2) stop("respawn did not return to the simulation origin");
          else respawn_confirmed_ = true;
        }
      }
    }
  }
  void tick() {
    timer_.expires_after(std::chrono::milliseconds(50));
    timer_.async_wait([this](beast::error_code ec) {
      if (ec || closed_ || closing_) return;
      double elapsed = std::chrono::duration<double>(Clock::now() - start_).count();
      if (config_.duration && elapsed >= *config_.duration) {
        duration_reached_ = true;
        closing_ = true;
        if (writes_.empty()) close();
        return;
      }
      if (!welcomed_at_) {
        if (elapsed > 5) { stop("welcome deadline exceeded"); return; }
      } else if (!ready_sent_) {
        if (std::chrono::duration<double>(Clock::now() - *welcomed_at_).count() >= config_.ready_after) {
          send({{"type", "ready"}});  // diagnostic only: no engine preparation exists here
          ready_sent_ = true;
        }
      } else if (!respawn_seq_ || respawn_confirmed_) {
        ++seq_;
        if (!respawn_seq_ && config_.respawn_after && elapsed >= *config_.respawn_after) {
          send({{"type", "respawn"}, {"seq", seq_}, {"destination", "airport"}});
          respawn_seq_ = seq_;
        } else {
          send({{"type", "input"}, {"seq", seq_}, {"movement", {{"x", std::cos(elapsed)}, {"y", std::sin(elapsed)}}}});
        }
      }
      tick();
    });
  }
  void close() {
    ws_.async_close(websocket::close_code::normal, [this](beast::error_code) { closed_ = true; timer_.cancel(); });
  }
  void stop(const std::string& why) {
    if (error_.empty()) error_ = why;
    closed_ = true;
    timer_.cancel();
    beast::error_code ignored;
    beast::get_lowest_layer(ws_).socket().close(ignored);
  }

  asio::io_context& io_;
  websocket::stream<beast::tcp_stream> ws_;
  asio::steady_timer timer_;
  beast::flat_buffer buffer_;
  std::deque<std::string> writes_;
  Config config_;
  std::string token_;
  Roster roster_;
  Clock::time_point start_;
  std::optional<Clock::time_point> welcomed_at_;
  std::optional<std::uint64_t> respawn_seq_;
  std::uint64_t seq_ = 0;
  std::size_t max_peers_ = 0, peer_respawns_ = 0;
  std::set<std::string> seen_;
  std::map<std::string, std::size_t> departures_;
  std::string error_;
  bool ready_sent_ = false, respawn_confirmed_ = false, duration_reached_ = false, closing_ = false, closed_ = false;
};
}  // namespace

int main(int argc, char** argv) {
  try {
    auto config = parse(argc, argv);
    const char* token = std::getenv("VITA_JOIN_TOKEN");
    if (!token || std::string(token).size() < 24) throw std::runtime_error("set VITA_JOIN_TOKEN to the server token");
    asio::io_context io;
    Client client(io, std::move(config), token);
    client.run();
    return client.finish();
  } catch (const std::exception& e) {
    std::cerr << e.what() << "\n";
    return 1;
  }
}
