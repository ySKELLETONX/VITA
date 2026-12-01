-- Nicknames bound to a secret that only the player's launcher knows (its hash
-- is kept here), and bans by account or by IP address.
CREATE TABLE vita_accounts (
    name_key TEXT PRIMARY KEY CHECK (length(name_key) BETWEEN 1 AND 96),
    display_name TEXT NOT NULL,
    secret_hash TEXT NOT NULL CHECK (length(secret_hash) = 64),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    last_seen TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
) STRICT;
CREATE INDEX vita_accounts_secret ON vita_accounts (secret_hash);
CREATE TABLE vita_bans (
    kind TEXT NOT NULL CHECK (kind IN ('account', 'ip')),
    value TEXT NOT NULL CHECK (length(value) BETWEEN 1 AND 96),
    reason TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    expires_at INTEGER, -- unix seconds; NULL never expires
    PRIMARY KEY (kind, value)
) STRICT;
