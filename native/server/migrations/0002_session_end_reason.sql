-- Why a session ended. NULL means still open, or ended before this migration.
-- 'server_restart' marks sessions left open by a server process that stopped
-- without finalizing them; their real disconnect time is unknown.
ALTER TABLE vita_sessions
    ADD COLUMN end_reason TEXT
    CHECK (end_reason IN ('quit', 'timeout', 'connection_lost', 'protocol_error', 'shutdown', 'server_restart'));
