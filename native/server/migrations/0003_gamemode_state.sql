-- Durable per-mode, per-scope key/value documents. Revisions provide
-- compare-and-swap writes across concurrent callbacks and server restarts.
CREATE TABLE vita_gamemode_state (
    mode TEXT NOT NULL CHECK (length(mode) BETWEEN 1 AND 64),
    scope TEXT NOT NULL CHECK (length(scope) BETWEEN 1 AND 64),
    key TEXT NOT NULL CHECK (length(key) BETWEEN 1 AND 64),
    value TEXT NOT NULL CHECK (json_valid(value)),
    revision INTEGER NOT NULL DEFAULT 1 CHECK (revision > 0),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    PRIMARY KEY (mode, scope, key)
) STRICT;
