-- jokes module: local + global jokes protocol with moderation
CREATE TABLE IF NOT EXISTS jokes (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    guild_id BIGINT NULL REFERENCES guilds(guild_id) ON DELETE CASCADE,
    content TEXT NOT NULL,
    category VARCHAR(64) NOT NULL DEFAULT 'general',
    scope VARCHAR(16) NOT NULL DEFAULT 'guild',
    visibility_status VARCHAR(32) NOT NULL DEFAULT 'private',
    is_active BOOLEAN DEFAULT TRUE, 
    created_by BIGINT NOT NULL,
    approved_by BIGINT NULL,
    source_guild_id BIGINT NULL REFERENCES guilds(guild_id) ON DELETE SET NULL,
    report_count INT NOT NULL DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_jokes_scope
        CHECK(scope IN ('guild', 'global')),
    CONSTRAINT chk_jokes_visibility_status
        CHECK(visibility_status IN ('private', 'pending_global', 'global_approved', 'rejected')),
    CONSTRAINT chk_jokes_report_count_non_negative
        CHECK(report_count >= 0),
    CONSTRAINT chk_jokes_scope_guild_id
        CHECK(
            (scope = 'guild' AND guild_id IS NOT NULL) 
            OR
            (scope = 'global' AND guild_id IS NULL)
        )
);

CREATE INDEX IF NOT EXISTS idx_jokes_guild_active_category
ON jokes(guild_id, is_active, category);

CREATE INDEX IF NOT EXISTS idx_jokes_global_active_status
ON jokes(scope, visibility_status, is_active);

CREATE INDEX IF NOT EXISTS idx_jokes_created_by
ON jokes(created_by);

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_trigger WHERE tgname = 'update_jokes_timestamp'    
    ) THEN
        CREATE TRIGGER update_jokes_timestamp BEFORE UPDATE ON jokes
        FOR EACH ROW EXECUTE FUNCTION update_timestamp();
        END IF;
END;
$$;


