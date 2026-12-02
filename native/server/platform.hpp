#pragma once
// What differs between Windows and Linux for the server: text encodings, where the
// program lives, finding programs, and the configuration file beside the executable.
#include <algorithm>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <map>
#include <random>
#include <stdexcept>
#include <string>

#ifdef _WIN32
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#else
#include <unistd.h>
#endif

namespace vita::platform {

#ifdef _WIN32
inline std::wstring wide(const std::string& utf8) {
    const int n = MultiByteToWideChar(CP_UTF8, 0, utf8.data(), static_cast<int>(utf8.size()), nullptr, 0);
    std::wstring out(static_cast<std::size_t>(n), L'\0');
    MultiByteToWideChar(CP_UTF8, 0, utf8.data(), static_cast<int>(utf8.size()), out.data(), n);
    return out;
}
inline std::string utf8(const std::wstring& text) {
    const int n = WideCharToMultiByte(CP_UTF8, 0, text.data(), static_cast<int>(text.size()), nullptr, 0, nullptr, nullptr);
    std::string out(static_cast<std::size_t>(n), '\0');
    WideCharToMultiByte(CP_UTF8, 0, text.data(), static_cast<int>(text.size()), out.data(), n, nullptr, nullptr);
    return out;
}
#endif

inline std::string text(const std::filesystem::path& path) {
    const auto u = path.u8string();
    return {u.begin(), u.end()};
}
inline std::filesystem::path path(const std::string& utf8_text) {
    return std::filesystem::path(std::u8string(utf8_text.begin(), utf8_text.end()));
}

// The configuration file's values; the real environment wins over them.
inline std::map<std::string, std::string>& file_values() {
    static std::map<std::string, std::string> values;
    return values;
}

// UTF-8 on every system.
inline std::string env(const std::string& key, const std::string& fallback = {}) {
#ifdef _WIN32
    const wchar_t* value = _wgetenv(wide(key).c_str());
    if (value) return utf8(value);
#else
    const char* value = std::getenv(key.c_str());
    if (value) return value;
#endif
    const auto it = file_values().find(key);
    return it == file_values().end() ? fallback : it->second;
}

inline bool has_env(const std::string& key) {
#ifdef _WIN32
    return _wgetenv(wide(key).c_str()) != nullptr;
#else
    return std::getenv(key.c_str()) != nullptr;
#endif
}

inline void set_env(const std::string& key, const std::string& value) {
#ifdef _WIN32
    _wputenv_s(wide(key).c_str(), wide(value).c_str());
#else
    setenv(key.c_str(), value.c_str(), 1);
#endif
}

inline std::filesystem::path executable_dir() {
#ifdef _WIN32
    std::wstring buffer(32768, L'\0');
    const DWORD n = GetModuleFileNameW(nullptr, buffer.data(), static_cast<DWORD>(buffer.size()));
    if (n == 0 || n >= buffer.size()) throw std::runtime_error("could not find the program's folder");
    buffer.resize(n);
    return std::filesystem::path(buffer).parent_path();
#else
    return std::filesystem::read_symlink("/proc/self/exe").parent_path();
#endif
}

// A program by name on PATH, or as given when it is a path already.
inline std::string find_program(const std::string& name) {
    if (name.find('/') != std::string::npos || name.find('\\') != std::string::npos) return name;
    const std::string list = env("PATH");
#ifdef _WIN32
    const char separator = ';';
    const std::string file = name + ".exe";
#else
    const char separator = ':';
    const std::string& file = name;
#endif
    for (std::size_t begin = 0; begin <= list.size();) {
        const auto end = std::min(list.find(separator, begin), list.size());
        if (end > begin) {
            const auto candidate = path(list.substr(begin, end - begin)) / file;
            std::error_code ec;
            if (std::filesystem::is_regular_file(candidate, ec)) return text(candidate);
        }
        begin = end + 1;
    }
    throw std::runtime_error(name + " was not found on PATH");
}

// KEY=value lines; blank lines and lines starting with # are skipped.
inline void load_config(const std::filesystem::path& file) {
    std::ifstream in(file, std::ios::binary);
    if (!in) throw std::runtime_error("could not read " + text(file));
    std::string line;
    bool first = true;
    while (std::getline(in, line)) {
        if (first && line.rfind("\xEF\xBB\xBF", 0) == 0) line.erase(0, 3);
        first = false;
        while (!line.empty() && (line.back() == '\r' || line.back() == ' ' || line.back() == '\t')) line.pop_back();
        if (line.empty() || line.front() == '#') continue;
        const auto equals = line.find('=');
        if (equals == std::string::npos || equals == 0) throw std::runtime_error("invalid line in " + text(file));
        const auto key = line.substr(0, equals);
        if (key.rfind("VITA_", 0) != 0) continue;
        file_values()[key] = line.substr(equals + 1);
        // Gamemode processes read their own settings from the environment; the token is not theirs.
        if (key != "VITA_JOIN_TOKEN" && key != "VITA_ADMIN_TOKEN" && !has_env(key)) set_env(key, line.substr(equals + 1));
    }
}

inline std::string random_hex(std::size_t bytes) {
    std::random_device source;
    const char* digits = "0123456789abcdef";
    std::string out;
    for (std::size_t i = 0; i < bytes; ++i) {
        const auto value = source() & 0xff;
        out += digits[value >> 4];
        out += digits[value & 15];
    }
    return out;
}

// The first start by double click: a closed server, on this PC only.
inline void create_config(const std::filesystem::path& file) {
    std::ofstream out(file, std::ios::binary);
    out << "# Configuracao do servidor VITA. Salve em UTF-8 e reinicie o servidor.\r\n"
           "# VITA_JOIN_TOKEN e secreto: nao publique este arquivo.\r\n"
           "VITA_JOIN_TOKEN=" << random_hex(32) << "\r\n"
           "# 127.0.0.1 = so este PC; 0.0.0.0 = todas as redes.\r\n"
           "VITA_BIND=127.0.0.1:7788\r\n"
           "# 1 = entra quem tem o launcher, so com o nickname, na sala VITA_LOBBY; 0 = exige o token.\r\n"
           "VITA_PUBLIC=0\r\n"
           "VITA_SERVER_NAME=VITA\r\n"
           "VITA_SERVER_DESCRIPTION=\r\n"
           "VITA_LOBBY=amigos\r\n"
           "# Ponto de chegada no jogo: x,y,z,heading. Sem ele o launcher nao entra.\r\n"
           "VITA_AIRPORT_ENGINE=\r\n"
           "# Lista de servidores (http://host:porta); vazio nao anuncia.\r\n"
           "VITA_DIRECTORY_URL=\r\n"
           "# none, js, csharp ou csharp-host.\r\n"
           "VITA_GAMEMODE=none\r\n"
           "# 1 = todos jogam com a historia concluida: sem missoes e tudo liberado (a ponte aplica no jogo).\r\n"
           "VITA_STORY_COMPLETE=0\r\n"
           "# Pasta de saves de onde todo jogador comeca (tools/story_save.py); o launcher nao usa o save do jogador.\r\n"
           "VITA_START_SAVE=\r\n"
           "# Dono do nickname: off, optional ou required (aberto: optional).\r\n"
           "# VITA_ACCOUNTS=optional\r\n"
           "# Administracao em http://127.0.0.1:7788/v1/admin (scripts/Vita-Admin.ps1); vazio desliga.\r\n"
           "VITA_ADMIN_TOKEN=" << random_hex(32) << "\r\n"
           "# Copias do banco: pasta, intervalo em minutos (0 = so quando pedido) e quantas manter.\r\n"
           "VITA_BACKUP_DIR=\r\n"
           "VITA_BACKUP_MINUTES=0\r\n"
           "VITA_BACKUP_KEEP=7\r\n"
           "# Mundo inicial das salas e salas com token proprio (JSON; veja docs/shared-world.md).\r\n"
           "VITA_WORLD_FILE=\r\n"
           "VITA_ROOMS_FILE=\r\n";
    out.close();
    if (!out) throw std::runtime_error("could not write " + text(file));
}

} // namespace vita::platform
