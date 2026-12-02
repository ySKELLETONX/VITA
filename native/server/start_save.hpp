#pragma once
// VITA_START_SAVE: the saves folder every player of this server starts from (tools/story_save.py makes it:
// story finished, no missions, everything unlocked). The launcher downloads it from /v1/start-save, checks
// the SHA-256 announced in /v1/status and plays from an isolated profile, never from the player's own saves.
//
// Archive, little endian: "VITASAVE", u32 version (1), u32 file count, then per file
// u16 path length, path (relative, '/' separated, [A-Za-z0-9._~-] segments), u32 size, bytes.
#include <algorithm>
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <iterator>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

namespace vita {
constexpr std::size_t start_save_max_files = 256;
constexpr std::uintmax_t start_save_max_bytes = 32u << 20;

inline bool start_save_segment(const std::string& s) {
  if (s.empty() || s == "." || s == ".." || s.size() > 128) return false;
  return std::all_of(s.begin(), s.end(), [](unsigned char c) {
    return (c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') || c == '.' || c == '_' || c == '~' || c == '-';
  });
}

inline std::string pack_start_save(const std::filesystem::path& folder) {
  namespace fs = std::filesystem;
  if (!fs::is_directory(folder)) throw std::runtime_error("VITA_START_SAVE must be a folder");
  std::vector<std::pair<std::string, fs::path>> files;
  std::uintmax_t total = 0;
  for (const auto& entry : fs::recursive_directory_iterator(folder)) {
    if (entry.is_symlink()) throw std::runtime_error("VITA_START_SAVE: links are not accepted");
    if (!entry.is_regular_file()) continue;
    std::string rel;
    for (const auto& part : fs::relative(entry.path(), folder)) {
      const auto segment = part.generic_u8string();
      const std::string text(segment.begin(), segment.end());
      if (!start_save_segment(text)) throw std::runtime_error("VITA_START_SAVE: unexpected file name " + text);
      rel += (rel.empty() ? "" : "/") + text;
    }
    total += entry.file_size();
    files.emplace_back(rel, entry.path());
  }
  if (files.empty() || files.size() > start_save_max_files || total > start_save_max_bytes)
    throw std::runtime_error("VITA_START_SAVE must hold 1..256 files and at most 32 MiB");
  std::sort(files.begin(), files.end());
  std::string out = "VITASAVE";
  const auto u32 = [&out](std::uint32_t v) { for (int i = 0; i < 4; ++i) out += static_cast<char>((v >> (8 * i)) & 0xff); };
  u32(1);
  u32(static_cast<std::uint32_t>(files.size()));
  for (const auto& [rel, path] : files) {
    std::ifstream in(path, std::ios::binary);
    std::string bytes((std::istreambuf_iterator<char>(in)), std::istreambuf_iterator<char>());
    if (!in.good() && !in.eof()) throw std::runtime_error("VITA_START_SAVE: cannot read " + rel);
    out += static_cast<char>(rel.size() & 0xff);
    out += static_cast<char>(rel.size() >> 8);
    out += rel;
    u32(static_cast<std::uint32_t>(bytes.size()));
    out += bytes;
  }
  return out;
}
}  // namespace vita
