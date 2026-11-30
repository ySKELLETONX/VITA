#pragma once
// Tells a VITA directory that this server is up, every 30 s. The directory only
// takes the port (and, when it trusts this host, an address): name, players and
// everything else it reads itself from this server's /v1/status.
#include <boost/asio.hpp>
#include <boost/beast.hpp>
#include <nlohmann/json.hpp>

#include <chrono>
#include <cstdint>
#include <iostream>
#include <memory>
#include <optional>
#include <stdexcept>
#include <string>
#include <utility>

namespace vita {

struct DirectoryTarget { std::string host, port, base; };

// http://host[:port][/base]. No TLS here: the directory calls the server back
// before listing it, so a forged announcement lists nothing that is not there.
inline DirectoryTarget parse_directory(std::string url) {
    const std::string scheme = "http://";
    if (url.rfind(scheme, 0) != 0) throw std::runtime_error("VITA_DIRECTORY_URL must start with http://");
    url.erase(0, scheme.size());
    DirectoryTarget target;
    if (auto slash = url.find('/'); slash != std::string::npos) { target.base = url.substr(slash); url.erase(slash); }
    while (!target.base.empty() && target.base.back() == '/') target.base.pop_back();
    target.port = "80";
    if (auto colon = url.rfind(':'); colon != std::string::npos) { target.port = url.substr(colon + 1); url.erase(colon); }
    target.host = url;
    const std::string safe = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-_";
    if (target.host.empty() || target.host.find_first_not_of(safe) != std::string::npos ||
        target.port.empty() || target.port.size() > 5 || target.port.find_first_not_of("0123456789") != std::string::npos ||
        target.base.find_first_not_of(safe + "/") != std::string::npos)
        throw std::runtime_error("VITA_DIRECTORY_URL must be http://host[:port][/path]");
    return target;
}

inline std::uint16_t parse_public_port(const std::string& text) {
    const bool digits = !text.empty() && text.size() <= 5 && text.find_first_not_of("0123456789") == std::string::npos;
    const auto port = digits ? std::stoul(text) : 0UL;
    if (port < 1 || port > 65535) throw std::runtime_error("VITA_PUBLIC_PORT must be 1..65535");
    return static_cast<std::uint16_t>(port);
}

// Valid UTF-8 (checked by the JSON serialiser), no control characters, length in characters.
inline bool valid_label(const std::string& text, std::size_t min, std::size_t max) {
    std::size_t count = 0;
    for (unsigned char c : text) {
        if (c < 0x20 || c == 0x7f) return false;
        if ((c & 0xc0) != 0x80) ++count;
    }
    try { (void)nlohmann::json(text).dump(); } catch (const nlohmann::json::exception&) { return false; }
    return count >= min && count <= max;
}

class Announcer : public std::enable_shared_from_this<Announcer> {
    using tcp = boost::asio::ip::tcp;
    using error_code = boost::beast::error_code;
    boost::asio::io_context& io_;
    DirectoryTarget target_;
    std::string body_;
    boost::asio::steady_timer timer_;
    tcp::resolver resolver_;
    bool stopped_ = false;
    std::optional<bool> last_ok_;

    struct Call {
        boost::beast::tcp_stream stream;
        boost::beast::flat_buffer buffer;
        boost::beast::http::request<boost::beast::http::string_body> request;
        boost::beast::http::response_parser<boost::beast::http::string_body> parser;
        explicit Call(boost::asio::io_context& io) : stream(io) { parser.body_limit(4096); }
    };
    std::weak_ptr<Call> call_;

    void done(bool ok, const std::string& why) {
        // One line per change of state, not one per heartbeat.
        if (!stopped_ && last_ok_ != ok) std::cerr << (ok ? std::string("directory: listed\n") : "directory: not listed: " + why + "\n");
        last_ok_ = ok;
    }
    void announce() {
        namespace http = boost::beast::http;
        auto self = shared_from_this();
        resolver_.async_resolve(target_.host, target_.port, [self](error_code ec, tcp::resolver::results_type found) {
            if (self->stopped_) return;
            if (ec) { self->done(false, ec.message()); return; }
            auto call = std::make_shared<Call>(self->io_);
            self->call_ = call;
            call->request.method(http::verb::post);
            call->request.target(self->target_.base + "/v1/announce");
            call->request.version(11);
            call->request.set(http::field::host, self->target_.host + ":" + self->target_.port);
            call->request.set(http::field::content_type, "application/json");
            call->request.set(http::field::connection, "close");
            call->request.body() = self->body_;
            call->request.prepare_payload();
            call->stream.expires_after(std::chrono::seconds(10));
            call->stream.async_connect(found, [self, call](error_code failed, const tcp::endpoint&) {
                if (failed) { self->done(false, failed.message()); return; }
                http::async_write(call->stream, call->request, [self, call](error_code unsent, std::size_t) {
                    if (unsent) { self->done(false, unsent.message()); return; }
                    http::async_read(call->stream, call->buffer, call->parser, [self, call](error_code unread, std::size_t) {
                        if (unread) { self->done(false, unread.message()); return; }
                        const auto status = call->parser.get().result_int();
                        self->done(status == 200, "directory answered " + std::to_string(status));
                    });
                });
            });
        });
        timer_.expires_after(std::chrono::seconds(30));
        timer_.async_wait([self](error_code ec) { if (!ec && !self->stopped_) self->announce(); });
    }

public:
    Announcer(boost::asio::io_context& io, DirectoryTarget target, const std::string& address, std::uint16_t port)
        : io_(io), target_(std::move(target)), timer_(io), resolver_(io) {
        nlohmann::json body = {{"port", port}};
        if (!address.empty()) {
            if (!valid_label(address, 1, 253)) throw std::runtime_error("VITA_PUBLIC_ADDRESS must be a host name or IP address");
            body["address"] = address;
        }
        body_ = body.dump();
    }
    void start() { announce(); }
    void stop() {
        stopped_ = true;
        timer_.cancel();
        resolver_.cancel();
        if (auto call = call_.lock()) call->stream.cancel();
    }
};

} // namespace vita
