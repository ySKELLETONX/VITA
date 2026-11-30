CREATE TABLE vita_sessions (
    id TEXT PRIMARY KEY,
    room TEXT NOT NULL CHECK (length(room) BETWEEN 1 AND 32),
    display_name TEXT NOT NULL,
    connected_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    disconnected_at TEXT,
    final_x REAL,
    final_y REAL
) STRICT;
CREATE INDEX vita_sessions_room_connected ON vita_sessions (room, connected_at DESC);
