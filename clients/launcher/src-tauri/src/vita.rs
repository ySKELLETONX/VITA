//! VITA servers: the list from the directory, and joining one with a nickname.
//!
//! Joining plays the chosen project the usual way (the window runs Play) and then
//! starts the bridge for that game's process, which waits for the player to be in the
//! world and connects. No token is ever asked for or sent: only open servers are joined.
//!
//! Errors and stages reach the window as fixed words (`closed`, `waiting_move`): the window
//! has their texts in every language.

use crate::brand;
use serde::{Deserialize, Serialize};
use std::io::{BufRead, BufReader, Read, Write};
use std::path::{Path, PathBuf};
use std::process::{Child, Command, Stdio};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};
use tauri::{Emitter, Manager};

const MAX_LIST: u64 = 1024 * 1024;
const MAX_STATUS: u64 = 16 * 1024;
const MAX_SERVERS: usize = 300;
const MAX_MANUAL: usize = 50;
/// The largest start save a server may announce (`VITA_START_SAVE`, native/server/start_save.hpp).
const MAX_START_SAVE: u64 = 40 * 1024 * 1024;

/// The saves folder the game plays from while a server with a start save is joined: never the
/// player's own. Play reads it (launcher.rs), and the session clears it when it ends.
static START_DATA: Mutex<Option<(String, PathBuf)>> = Mutex::new(None);

/// The data folder (`VICTORY_DATA_DIR`) to play `repo` from, when a joined server set one.
pub fn data_dir_for(repo: &str) -> Option<PathBuf> {
    START_DATA
        .lock()
        .unwrap()
        .as_ref()
        .filter(|(r, _)| r == repo)
        .map(|(_, data)| data.clone())
}

fn clear_start_data(repo: &str) {
    let mut data = START_DATA.lock().unwrap();
    if data.as_ref().is_some_and(|(r, _)| r == repo) {
        *data = None;
    }
}

/// The saves every player of a server starts from: its SHA-256 and size, from `/v1/status`.
#[derive(Clone, Serialize, PartialEq, Debug)]
struct StartSave {
    sha256: String,
    bytes: u64,
}

#[derive(Clone, Default, Serialize, Deserialize)]
#[serde(default)]
struct Settings {
    nickname: String,
    /// Empty: the launcher's own directory.
    directory: String,
    /// Servers the player added by address.
    manual: Vec<String>,
    /// The project last used to join.
    project: Option<String>,
}

#[derive(Clone, Serialize)]
struct Server {
    url: String,
    name: String,
    description: String,
    open: bool,
    lobby: String,
    players: u64,
    max_players: u64,
    /// The server has an arrival point in the game: without one, nobody can enter.
    entry_point: bool,
    online: bool,
    ping_ms: Option<u64>,
    manual: bool,
    /// The server decides how everyone starts (story finished, no missions): the launcher plays
    /// from these saves in a profile of their own, not from the player's.
    start_save: Option<StartSave>,
}

#[derive(Clone, Serialize)]
struct SessionView {
    server: String,
    url: String,
    repo: String,
    stage: &'static str,
    /// Why it ended, once `stage` is `ended`; null when the player left.
    error: Option<String>,
}

#[derive(Default)]
struct State {
    settings: Settings,
    servers: Vec<Server>,
    refreshing: bool,
    /// The directory did not answer.
    unreachable: bool,
    session: Option<SessionView>,
    cancel: Option<Arc<AtomicBool>>,
}

#[derive(Clone)]
pub struct Vita(Arc<Mutex<State>>);

#[derive(Serialize)]
pub struct View {
    nickname: String,
    directory: String,
    default_directory: &'static str,
    project: Option<String>,
    servers: Vec<Server>,
    refreshing: bool,
    unreachable: bool,
    session: Option<SessionView>,
    supported: bool,
}

fn file() -> PathBuf {
    brand::roaming_base().join(brand::FOLDER).join("vita.json")
}

fn save(settings: &Settings) {
    let Ok(json) = serde_json::to_string_pretty(settings) else {
        return;
    };
    let path = file();
    let temporary = path.with_extension("json.tmp");
    if let Some(dir) = path.parent() {
        let _ = std::fs::create_dir_all(dir);
    }
    let _ = std::fs::write(&temporary, json).and_then(|_| std::fs::rename(&temporary, &path));
}

impl Vita {
    pub fn load() -> Vita {
        let settings = std::fs::read_to_string(file())
            .ok()
            .and_then(|text| serde_json::from_str(&text).ok())
            .unwrap_or_default();
        Vita(Arc::new(Mutex::new(State {
            settings,
            ..Default::default()
        })))
    }

    fn view(&self) -> View {
        let s = self.0.lock().unwrap();
        View {
            nickname: s.settings.nickname.clone(),
            directory: s.settings.directory.clone(),
            default_directory: brand::DIRECTORY,
            project: s.settings.project.clone(),
            servers: s.servers.clone(),
            refreshing: s.refreshing,
            unreachable: s.unreachable,
            session: s.session.clone(),
            supported: cfg!(windows),
        }
    }

    fn stage(&self, handle: &tauri::AppHandle, stage: &'static str) {
        if let Some(session) = &mut self.0.lock().unwrap().session {
            session.stage = stage;
        }
        changed(handle);
    }
}

fn changed(handle: &tauri::AppHandle) {
    let _ = handle.emit("vita://changed", ());
}

/// The server's own rule for names (`valid_name`): 1 to 24 characters, no control ones.
fn valid_nickname(name: &str) -> bool {
    let n = name.chars().count();
    (1..=24).contains(&n) && name.trim() == name && !name.chars().any(char::is_control)
}

/// `host:port`, `ws://…` or `wss://…`, as the address the game client connects to.
fn server_url(text: &str) -> Option<String> {
    let text = text.trim();
    let full = if text.contains("://") {
        text.to_string()
    } else {
        format!("ws://{text}")
    };
    let mut url = url::Url::parse(&full).ok()?;
    if !matches!(url.scheme(), "ws" | "wss")
        || url.host_str().is_none_or(str::is_empty)
        || !url.username().is_empty()
        || url.password().is_some()
        || url.query().is_some()
        || url.fragment().is_some()
        || full.len() > 300
    {
        return None;
    }
    if url.path() == "/" || url.path().is_empty() {
        url.set_path("/v1/ws");
    }
    url.path().ends_with("/v1/ws").then(|| url.to_string())
}

/// Where a server tells about itself, next to where it is joined.
fn status_url(server: &str) -> Option<String> {
    let rest = server
        .strip_prefix("ws://")
        .map(|r| ("http://", r))
        .or_else(|| server.strip_prefix("wss://").map(|r| ("https://", r)))?;
    Some(format!(
        "{}{}status",
        rest.0,
        rest.1.strip_suffix("ws").filter(|r| r.ends_with("/v1/"))?
    ))
}

fn directory_url(text: &str) -> Option<String> {
    let text = text.trim().trim_end_matches('/');
    let text = if text.is_empty() {
        brand::DIRECTORY
    } else {
        text
    };
    let url = url::Url::parse(text).ok()?;
    (matches!(url.scheme(), "http" | "https")
        && url.host_str().is_some()
        && url.username().is_empty()
        && url.query().is_none()
        && text.len() <= 300)
        .then(|| text.to_string())
}

fn agent(seconds: u64) -> ureq::Agent {
    ureq::AgentBuilder::new()
        .timeout(Duration::from_secs(seconds))
        .redirects(0)
        .user_agent(brand::USER_AGENT)
        .build()
}

fn get(url: &str, seconds: u64, max: u64) -> Option<serde_json::Value> {
    let response = agent(seconds).get(url).call().ok()?;
    if response.status() != 200 {
        return None;
    }
    let mut body = Vec::new();
    response
        .into_reader()
        .take(max + 1)
        .read_to_end(&mut body)
        .ok()?;
    if body.len() as u64 > max {
        return None;
    }
    serde_json::from_slice(&body).ok()
}

/// A server's own words: no control or direction-changing characters, and a bounded length.
fn text(value: &serde_json::Value, max: usize) -> String {
    value
        .as_str()
        .unwrap_or_default()
        .chars()
        .filter(|c| {
            !c.is_control()
                && !matches!(c, '\u{200e}' | '\u{200f}' | '\u{202a}'..='\u{202e}' | '\u{2066}'..='\u{2069}')
        })
        .take(max)
        .collect()
}

fn describe(url: &str, manual: bool, status: Option<&serde_json::Value>, ping: u64) -> Server {
    let mut server = Server {
        url: url.to_string(),
        name: url::Url::parse(url)
            .ok()
            .and_then(|u| {
                Some(match u.port() {
                    Some(port) => format!("{}:{port}", u.host_str()?),
                    None => u.host_str()?.to_string(),
                })
            })
            .unwrap_or_default(),
        description: String::new(),
        open: false,
        lobby: "amigos".into(),
        players: 0,
        max_players: 0,
        entry_point: false,
        online: false,
        ping_ms: None,
        manual,
        start_save: None,
    };
    let Some(status) = status.filter(|s| s["project"] == "VITA") else {
        return server;
    };
    let about = &status["server"];
    server.online = true;
    server.ping_ms = Some(ping);
    let name = text(&about["name"], 48);
    if !name.trim().is_empty() {
        server.name = name;
    }
    server.description = text(&about["description"], 160);
    server.open = about["open"] == true;
    let lobby = about["lobby"].as_str().unwrap_or_default();
    if (1..=32).contains(&lobby.len())
        && lobby
            .bytes()
            .all(|b| b.is_ascii_alphanumeric() || b == b'-' || b == b'_')
    {
        server.lobby = lobby.into();
    }
    server.players = about["lobby_players"]
        .as_u64()
        .or(status["players"].as_u64())
        .unwrap_or(0)
        .min(9999);
    server.max_players = about["max_players"].as_u64().unwrap_or(0).min(9999);
    server.entry_point = status["game"]["airport_engine_point_configured"] == true;
    let start = &about["start_save"];
    if let (Some(sha), Some(bytes)) = (start["sha256"].as_str(), start["bytes"].as_u64()) {
        if sha.len() == 64
            && sha
                .bytes()
                .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
            && (16..=MAX_START_SAVE).contains(&bytes)
        {
            server.start_save = Some(StartSave {
                sha256: sha.into(),
                bytes,
            });
        }
    }
    server
}

/// One folder or file name of a start save: what the server packs (start_save_segment).
fn save_segment(s: &str) -> bool {
    !s.is_empty()
        && s != "."
        && s != ".."
        && s.len() <= 128
        && s.bytes()
            .all(|b| b.is_ascii_alphanumeric() || b".-_~".contains(&b))
}

/// "VITASAVE", u32 version 1, u32 count, then per file u16 path length, path, u32 size, bytes.
fn unpack_start_save(bytes: &[u8]) -> Option<Vec<(Vec<String>, &[u8])>> {
    let mut at = 0usize;
    let mut take = |n: usize| -> Option<&[u8]> {
        let part = bytes.get(at..at.checked_add(n)?)?;
        at += n;
        Some(part)
    };
    let u32le = |b: &[u8]| u32::from_le_bytes([b[0], b[1], b[2], b[3]]);
    if take(8)? != b"VITASAVE" || u32le(take(4)?) != 1 {
        return None;
    }
    let count = u32le(take(4)?) as usize;
    if !(1..=256).contains(&count) {
        return None;
    }
    let mut files = Vec::with_capacity(count);
    for _ in 0..count {
        let length = take(2)?;
        let length = u16::from_le_bytes([length[0], length[1]]) as usize;
        let path = std::str::from_utf8(take(length)?).ok()?;
        let parts: Vec<String> = path.split('/').map(str::to_string).collect();
        if !parts.iter().all(|p| save_segment(p)) {
            return None;
        }
        let size = u32le(take(4)?) as usize;
        files.push((parts, take(size)?));
    }
    drop(take);
    (at == bytes.len()).then_some(files)
}

/// Downloads the server's start save, checks it against the announced SHA-256 and writes it to a
/// fresh profile; returns the folder to play from (`VICTORY_DATA_DIR`).
fn prepare_start_save(server: &Server, wanted: &StartSave) -> Result<PathBuf, String> {
    let url = status_url(&server.url)
        .and_then(|u| {
            u.strip_suffix("status")
                .map(|base| format!("{base}start-save"))
        })
        .ok_or("start_save")?;
    let response = agent(30).get(&url).call().map_err(|_| "start_save")?;
    let mut body = Vec::new();
    response
        .into_reader()
        .take(MAX_START_SAVE + 1)
        .read_to_end(&mut body)
        .map_err(|_| "start_save")?;
    let got = ring::digest::digest(&ring::digest::SHA256, &body);
    let hex: String = got.as_ref().iter().map(|b| format!("{b:02x}")).collect();
    if body.len() as u64 != wanted.bytes || hex != wanted.sha256 {
        return Err("start_save".into());
    }
    let files = unpack_start_save(&body).ok_or("start_save")?;
    let profile = brand::local_base()
        .join(brand::FOLDER)
        .join("vita-profiles")
        .join(&wanted.sha256[..16]);
    // Fresh every time: the server's state, never what a previous session left behind.
    let _ = std::fs::remove_dir_all(&profile);
    let saves = profile.join("data").join("7952987A").join("saves");
    for (parts, bytes) in files {
        let path = parts.iter().fold(saves.clone(), |p, part| p.join(part));
        if let Some(dir) = path.parent() {
            std::fs::create_dir_all(dir).map_err(|_| "start_save")?;
        }
        std::fs::write(&path, bytes).map_err(|_| "start_save")?;
    }
    Ok(profile.join("data"))
}

fn probe(url: &str, manual: bool) -> Server {
    let started = Instant::now();
    let status = status_url(url).and_then(|u| get(&u, 4, MAX_STATUS));
    describe(
        url,
        manual,
        status.as_ref(),
        started.elapsed().as_millis() as u64,
    )
}

fn refresh(vita: &Vita, handle: &tauri::AppHandle) {
    let settings = {
        let mut s = vita.0.lock().unwrap();
        if s.refreshing {
            return;
        }
        s.refreshing = true;
        s.settings.clone()
    };
    changed(handle);
    let (vita, handle) = (vita.clone(), handle.clone());
    std::thread::spawn(move || {
        let list = directory_url(&settings.directory)
            .and_then(|base| get(&format!("{base}/v1/servers"), 8, MAX_LIST))
            .filter(|list| list["project"] == "VITA");
        let mut urls: Vec<(String, bool)> =
            settings.manual.iter().cloned().map(|u| (u, true)).collect();
        if let Some(found) = list.as_ref().and_then(|l| l["servers"].as_array()) {
            for url in found
                .iter()
                .filter_map(|s| s["url"].as_str())
                .filter_map(server_url)
            {
                if urls.len() < MAX_SERVERS && !urls.iter().any(|(u, _)| *u == url) {
                    urls.push((url, false));
                }
            }
        }
        let next = Mutex::new(urls.into_iter());
        let done = Mutex::new(Vec::new());
        std::thread::scope(|scope| {
            for _ in 0..16 {
                scope.spawn(|| loop {
                    let Some((url, manual)) = next.lock().unwrap().next() else {
                        return;
                    };
                    let server = probe(&url, manual);
                    done.lock().unwrap().push(server);
                });
            }
        });
        let mut servers = done.into_inner().unwrap();
        // A listed server this PC cannot reach is of no use; one the player added stays, as offline.
        servers.retain(|s| s.online || s.manual);
        servers.sort_by(|a, b| {
            (b.online, b.open, b.players)
                .cmp(&(a.online, a.open, a.players))
                .then_with(|| a.name.cmp(&b.name))
        });
        {
            let mut s = vita.0.lock().unwrap();
            s.servers = servers;
            s.unreachable = list.is_none();
            s.refreshing = false;
        }
        changed(&handle);
    });
}

/// The bridge program: next to the launcher, else the project's own script run by Python.
fn bridge_command() -> Option<Command> {
    let exe = std::env::current_exe().ok()?;
    let dir = exe.parent()?;
    let name = if cfg!(windows) {
        "vita_bridge.exe"
    } else {
        "vita_bridge"
    };
    for program in [dir.join("bridge").join(name), dir.join(name)] {
        if program.is_file() {
            return Some(Command::new(program));
        }
    }
    let script = bridge_script(dir)?;
    let mut command = Command::new("python");
    command.arg("-u").arg(script);
    Some(command)
}

fn bridge_script(from: &Path) -> Option<PathBuf> {
    from.ancestors()
        .map(|dir| dir.join("tools").join("vita_bridge.py"))
        .find(|script| script.is_file())
}

/// What a line of the bridge's output says about the session.
fn stage_of(kind: &str) -> Option<&'static str> {
    Some(match kind {
        "waiting_image" => "waiting_image",
        "waiting_world" => "waiting_world",
        "waiting_move" => "waiting_move",
        "world_ready" | "welcome" => "connecting",
        "ready_sent" => "online",
        "connection_lost" | "reconnecting" => "reconnecting",
        _ => return None,
    })
}

/// How a run of the bridge ended.
enum End {
    Left,
    GameClosed,
    Failed(String),
}

fn stop_bridge(child: &mut Child) {
    // Its input closing asks it to take its clones out of the game; ended by force if it does not.
    drop(child.stdin.take());
    let end = Instant::now() + Duration::from_secs(12);
    while Instant::now() < end {
        if !matches!(child.try_wait(), Ok(None)) {
            return;
        }
        std::thread::sleep(Duration::from_millis(100));
    }
    let _ = child.kill();
    let _ = child.wait();
}

fn run_bridge(
    vita: &Vita,
    handle: &tauri::AppHandle,
    server: &Server,
    nickname: &str,
    pid: u32,
    cancel: &AtomicBool,
) -> End {
    let Some(mut command) = bridge_command() else {
        return End::Failed("bridge_missing".into());
    };
    command
        .args(["--pid", &pid.to_string()])
        .arg(format!("--url={}", server.url))
        .arg(format!("--room={}", server.lobby))
        .arg(format!("--name={nickname}"))
        .args([
            "--open",
            "--engine-teleport",
            "--wait-world",
            "--stop-on-stdin",
        ])
        .env_remove("VITA_JOIN_TOKEN")
        .env("PYTHONUNBUFFERED", "1")
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped());
    crate::hide_window(&mut command);
    let Ok(mut child) = command.spawn() else {
        return End::Failed("bridge_missing".into());
    };
    let logs = brand::local_base().join(brand::FOLDER).join("logs");
    let _ = std::fs::create_dir_all(&logs);
    let log = Arc::new(Mutex::new(
        std::fs::File::create(logs.join("vita-bridge.log")).ok(),
    ));
    let write = |log: &Mutex<Option<std::fs::File>>, line: &str| {
        if let Some(file) = &mut *log.lock().unwrap() {
            let _ = writeln!(file, "{line}");
        }
    };
    let reason = Arc::new(Mutex::new(None::<String>));
    let mut readers = Vec::new();
    if let Some(out) = child.stdout.take() {
        let (vita, handle, reason, log) =
            (vita.clone(), handle.clone(), reason.clone(), log.clone());
        readers.push(std::thread::spawn(move || {
            for line in BufReader::new(out).lines().map_while(Result::ok) {
                write(&log, &line);
                let Ok(event) = serde_json::from_str::<serde_json::Value>(&line) else {
                    continue;
                };
                let kind = event["kind"].as_str().unwrap_or_default();
                match kind {
                    "game_exited" | "runtime_unsupported" => {
                        *reason.lock().unwrap() = Some(kind.into())
                    }
                    "join_refused" => {
                        *reason.lock().unwrap() =
                            Some(event["code"].as_str().unwrap_or("join_denied").into())
                    }
                    _ => {}
                }
                if let Some(stage) = stage_of(kind) {
                    vita.stage(&handle, stage);
                }
            }
        }));
    }
    if let Some(err) = child.stderr.take() {
        let log = log.clone();
        readers.push(std::thread::spawn(move || {
            for line in BufReader::new(err).lines().map_while(Result::ok) {
                write(&log, &line);
            }
        }));
    }
    let mut left = false;
    loop {
        if cancel.load(Ordering::Relaxed) {
            left = true;
            stop_bridge(&mut child);
            break;
        }
        match child.try_wait() {
            Ok(None) => std::thread::sleep(Duration::from_millis(200)),
            _ => break,
        }
    }
    for reader in readers {
        let _ = reader.join();
    }
    let reason = reason.lock().unwrap().take();
    match reason.as_deref() {
        _ if left => End::Left,
        Some("game_exited") => End::GameClosed,
        Some(other) => End::Failed(other.into()),
        None => End::Failed("bridge_failed".into()),
    }
}

/// Waits for the project's game, then keeps the bridge on it until the player leaves or it closes.
fn session(
    vita: Vita,
    handle: tauri::AppHandle,
    server: Server,
    nickname: String,
    repo: String,
    cancel: Arc<AtomicBool>,
) {
    let mut dead = None;
    let mut seen_running = false;
    let mut restart_until: Option<Instant> = None;
    let error = loop {
        if cancel.load(Ordering::Relaxed) {
            break None;
        }
        let (running, pid) = handle
            .state::<crate::Shared>()
            .app
            .lock()
            .unwrap()
            .play_state(&repo);
        seen_running |= running;
        if let Some(pid) = pid.filter(|pid| Some(*pid) != dead) {
            match run_bridge(&vita, &handle, &server, &nickname, pid, &cancel) {
                End::Left => break None,
                End::Failed(reason) => break Some(reason),
                End::GameClosed => {
                    // The F1 menu's "save and restart" closes the game and starts it again.
                    dead = Some(pid);
                    restart_until = Some(Instant::now() + Duration::from_secs(20));
                    vita.stage(&handle, "starting");
                }
            }
        } else if (seen_running && !running) || restart_until.is_some_and(|t| Instant::now() > t) {
            break Some("game_exited".into());
        }
        std::thread::sleep(Duration::from_millis(500));
    };
    clear_start_data(&repo);
    {
        let mut s = vita.0.lock().unwrap();
        // Only this session's own state: the player may have started another one since.
        if s.cancel.as_ref().is_some_and(|c| Arc::ptr_eq(c, &cancel)) {
            s.cancel = None;
            match error {
                None => s.session = None,
                Some(reason) => {
                    if let Some(session) = &mut s.session {
                        session.stage = "ended";
                        session.error = Some(reason);
                    }
                }
            }
        }
    }
    changed(&handle);
}

#[tauri::command]
pub fn vita_state(vita: tauri::State<'_, Vita>) -> View {
    vita.view()
}

#[tauri::command]
pub fn vita_refresh(vita: tauri::State<'_, Vita>, handle: tauri::AppHandle) {
    refresh(&vita, &handle);
}

#[tauri::command]
pub fn vita_set_nickname(name: String, vita: tauri::State<'_, Vita>) -> Result<(), String> {
    let name = name.trim();
    if !name.is_empty() && !valid_nickname(name) {
        return Err("nickname".into());
    }
    let mut s = vita.0.lock().unwrap();
    s.settings.nickname = name.into();
    save(&s.settings);
    Ok(())
}

#[tauri::command]
pub fn vita_set_directory(
    url: String,
    vita: tauri::State<'_, Vita>,
    handle: tauri::AppHandle,
) -> Result<(), String> {
    directory_url(&url).ok_or("address")?;
    {
        let mut s = vita.0.lock().unwrap();
        s.settings.directory = url.trim().trim_end_matches('/').into();
        save(&s.settings);
    }
    refresh(&vita, &handle);
    Ok(())
}

#[tauri::command]
pub fn vita_add_server(
    address: String,
    vita: tauri::State<'_, Vita>,
    handle: tauri::AppHandle,
) -> Result<(), String> {
    let url = server_url(&address).ok_or("address")?;
    {
        let mut s = vita.0.lock().unwrap();
        if s.settings.manual.len() >= MAX_MANUAL {
            return Err("too_many".into());
        }
        if !s.settings.manual.contains(&url) {
            s.settings.manual.push(url);
            save(&s.settings);
        }
    }
    refresh(&vita, &handle);
    Ok(())
}

#[tauri::command]
pub fn vita_remove_server(url: String, vita: tauri::State<'_, Vita>, handle: tauri::AppHandle) {
    {
        let mut s = vita.0.lock().unwrap();
        s.settings.manual.retain(|u| *u != url);
        s.servers
            .retain(|server| !(server.manual && server.url == url));
        save(&s.settings);
    }
    changed(&handle);
}

/// Gets ready to enter: the window starts the game next, unless it already runs (`true`).
#[tauri::command]
pub fn vita_join(
    url: String,
    repo: String,
    vita: tauri::State<'_, Vita>,
    shared: tauri::State<'_, crate::Shared>,
    handle: tauri::AppHandle,
) -> Result<bool, String> {
    if !cfg!(windows) {
        return Err("platform".into());
    }
    if bridge_command().is_none() {
        return Err("bridge_missing".into());
    }
    // One lock at a time: the session's thread takes the launcher's lock on its own.
    let pid = shared.app.lock().unwrap().play_state(&repo).1;
    let mut s = vita.0.lock().unwrap();
    if s.cancel.is_some() {
        return Err("in_session".into());
    }
    if !valid_nickname(&s.settings.nickname) {
        return Err("nickname".into());
    }
    let server = s
        .servers
        .iter()
        .find(|server| server.url == url)
        .cloned()
        .ok_or("offline")?;
    if !server.online {
        return Err("offline".into());
    }
    if !server.open {
        return Err("closed".into());
    }
    if !server.entry_point {
        return Err("entry_point".into());
    }
    if let Some(start) = &server.start_save {
        // The game must start from the server's saves: one already open plays the player's own.
        if pid.is_some() {
            return Err("restart_required".into());
        }
        let data = prepare_start_save(&server, start)?;
        *START_DATA.lock().unwrap() = Some((repo.clone(), data));
    }
    s.settings.project = Some(repo.clone());
    save(&s.settings);
    let cancel = Arc::new(AtomicBool::new(false));
    s.cancel = Some(cancel.clone());
    s.session = Some(SessionView {
        server: server.name.clone(),
        url,
        repo: repo.clone(),
        stage: "starting",
        error: None,
    });
    let (nickname, shared_vita, thread_handle) =
        (s.settings.nickname.clone(), (*vita).clone(), handle.clone());
    drop(s);
    std::thread::spawn(move || session(shared_vita, thread_handle, server, nickname, repo, cancel));
    changed(&handle);
    Ok(pid.is_some())
}

/// Leaves the server (the game goes on), or dismisses why the last session ended.
#[tauri::command]
pub fn vita_leave(vita: tauri::State<'_, Vita>, handle: tauri::AppHandle) {
    {
        let mut s = vita.0.lock().unwrap();
        match &s.cancel {
            Some(cancel) => {
                cancel.store(true, Ordering::Relaxed);
                if let Some(session) = &mut s.session {
                    session.stage = "leaving";
                }
            }
            None => s.session = None,
        }
    }
    changed(&handle);
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    fn pack(files: &[(&str, &[u8])]) -> Vec<u8> {
        let mut out = b"VITASAVE".to_vec();
        out.extend(1u32.to_le_bytes());
        out.extend((files.len() as u32).to_le_bytes());
        for (path, bytes) in files {
            out.extend((path.len() as u16).to_le_bytes());
            out.extend(path.as_bytes());
            out.extend((bytes.len() as u32).to_le_bytes());
            out.extend(*bytes);
        }
        out
    }

    #[test]
    fn a_start_save_unpacks_only_safe_relative_files() {
        let good = pack(&[
            ("0009/SARC0000~f3a9/v1/0", b"\x00\x01"),
            ("0009/SARC0000~f3a9/v1/manifest", b"m"),
        ]);
        let files = unpack_start_save(&good).unwrap();
        assert_eq!(files.len(), 2);
        assert_eq!(files[0].0, vec!["0009", "SARC0000~f3a9", "v1", "0"]);
        assert_eq!(files[0].1, b"\x00\x01");
        for bad in ["../x", "a/../b", "C:/x", "a\\b", "", "a//b", "a b"] {
            assert!(unpack_start_save(&pack(&[(bad, b"x")])).is_none(), "{bad}");
        }
        let mut long = good.clone();
        long.push(0);
        assert!(unpack_start_save(&long).is_none());
        assert!(unpack_start_save(&good[..good.len() - 1]).is_none());
    }

    #[test]
    fn a_start_save_is_taken_only_with_a_sound_hash_and_size() {
        let sha = "ab".repeat(32);
        let status = |start: serde_json::Value| json!({"project": "VITA", "server": {"name": "S", "open": true, "start_save": start}, "game": {}});
        let with = describe(
            "ws://h:1/v1/ws",
            false,
            Some(&status(json!({"sha256": sha, "bytes": 300}))),
            1,
        );
        assert_eq!(
            with.start_save,
            Some(StartSave {
                sha256: sha.clone(),
                bytes: 300
            })
        );
        for start in [
            json!(null),
            json!({"sha256": "AB".repeat(32), "bytes": 300}),
            json!({"sha256": sha, "bytes": MAX_START_SAVE + 1}),
            json!({"sha256": "ab", "bytes": 300}),
        ] {
            assert!(describe("ws://h:1/v1/ws", false, Some(&status(start)), 1)
                .start_save
                .is_none());
        }
    }

    #[test]
    fn addresses_become_the_place_to_connect_and_to_ask() {
        assert_eq!(
            server_url(" 10.0.0.1:7788 ").as_deref(),
            Some("ws://10.0.0.1:7788/v1/ws")
        );
        assert_eq!(
            server_url("wss://a.example/v1/ws").as_deref(),
            Some("wss://a.example/v1/ws")
        );
        for bad in [
            "",
            "http://a",
            "ws://u:p@a/v1/ws",
            "ws://a/other",
            "ws://a/?q=1",
            "a b",
        ] {
            assert_eq!(server_url(bad), None, "{bad}");
        }
        assert_eq!(
            status_url("ws://a:1/v1/ws").as_deref(),
            Some("http://a:1/v1/status")
        );
        assert_eq!(
            status_url("wss://a/v1/ws").as_deref(),
            Some("https://a/v1/status")
        );
        assert_eq!(status_url("ws://a/x"), None);
    }

    #[test]
    fn the_directory_is_the_launchers_own_unless_changed() {
        assert_eq!(directory_url(" ").as_deref(), Some(brand::DIRECTORY));
        assert_eq!(
            directory_url("https://d.example/").as_deref(),
            Some("https://d.example")
        );
        for bad in ["ftp://a", "nope", "http://u@a"] {
            assert_eq!(directory_url(bad), None, "{bad}");
        }
    }

    #[test]
    fn nicknames_follow_the_servers_rule() {
        for good in ["A", "João 1", &"é".repeat(24)] {
            assert!(valid_nickname(good), "{good}");
        }
        for bad in ["", " ", " a", "a\n", &"a".repeat(25)] {
            assert!(!valid_nickname(bad), "{bad:?}");
        }
    }

    #[test]
    fn what_a_server_says_is_cleaned() {
        let status = json!({"project": "VITA", "players": 9, "game": {"airport_engine_point_configured": true},
            "server": {"name": "\u{202e}Praia\n", "open": true, "lobby": "../x", "lobby_players": 2, "max_players": 32}});
        let s = describe("ws://a:1/v1/ws", false, Some(&status), 5);
        assert_eq!(
            (s.name.as_str(), s.lobby.as_str(), s.players),
            ("Praia", "amigos", 2)
        );
        assert!(s.online && s.open && s.entry_point);
        // A server from before this feature answers without `server`: closed.
        let old = describe(
            "ws://a:1/v1/ws",
            false,
            Some(&json!({"project": "VITA", "players": 1})),
            5,
        );
        assert!(old.online && !old.open && !old.entry_point && old.name == "a:1");
        assert!(!describe("ws://a/v1/ws", true, Some(&json!({"project": "x"})), 5).online);
        assert!(!describe("ws://a/v1/ws", true, None, 5).online);
    }

    #[test]
    fn the_project_script_is_found_from_the_build_folder() {
        let here = Path::new(env!("CARGO_MANIFEST_DIR"))
            .join("target")
            .join("release");
        if let Some(script) = bridge_script(&here) {
            assert!(script.ends_with("tools/vita_bridge.py"));
        }
    }
}
