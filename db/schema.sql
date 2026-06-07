-- Project MIME v2 - PostgreSQL Schema
-- Initial schema setup for Discord bot

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

----- CONFIGURATION TABLES -----

-- Guilds configuration table
CREATE TABLE IF NOT EXISTS guilds (
    guild_id BIGINT PRIMARY KEY,
    name VARCHAR(255),
    language VARCHAR(32) DEFAULT 'en',
    iso_language VARCHAR(10) DEFAULT 'en',
    notification_channel_id BIGINT,
    config JSONB DEFAULT '{}',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Users table (per-guild, per-user tracking)
CREATE TABLE IF NOT EXISTS users (
    user_id BIGINT NOT NULL,
    guild_id BIGINT NOT NULL,
    username VARCHAR(255),
    warning_count INT DEFAULT 0,
    last_warning TIMESTAMP,
    is_banned BOOLEAN DEFAULT FALSE,
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id, guild_id),
    FOREIGN KEY (guild_id) REFERENCES guilds(guild_id) ON DELETE CASCADE
);

-- Module configuration per guild
CREATE TABLE IF NOT EXISTS module_config (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    guild_id BIGINT NOT NULL,
    module_name VARCHAR(255) NOT NULL,
    is_enabled BOOLEAN DEFAULT TRUE,
    settings JSONB DEFAULT '{}',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(guild_id, module_name),
    FOREIGN KEY (guild_id) REFERENCES guilds(guild_id) ON DELETE CASCADE
);

-- Language config tables --

    -- Language table GUILDS (for multilingual support)
CREATE TABLE IF NOT EXISTS guild_translations (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    guild_id BIGINT NOT NULL REFERENCES guilds(guild_id) ON DELETE CASCADE,
    language VARCHAR(32) NOT NULL,
    translation_key VARCHAR(255) NOT NULL,
    translation_value TEXT NOT NULL,
    created_by BIGINT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(guild_id, language, translation_key)
);

    -- Language table USERS (for multilingual support)
CREATE TABLE IF NOT EXISTS user_language_preferences (
    user_id BIGINT PRIMARY KEY,
    language VARCHAR(32) NOT NULL,          -- User's specified language
    prefer_own_lang BOOLEAN DEFAULT FALSE,  -- Whether to prefer user's own language over guild default
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

---- MODULE SPECIFIC TABLES ----
-- Engine modules
    --Cooldown module
CREATE TABLE IF NOT EXISTS cooldown_rules (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    guild_id BIGINT NOT NULL REFERENCES guilds(guild_id) ON DELETE CASCADE,
    module_name VARCHAR(255) NOT NULL,
    limit_count INT NOT NULL,
    period_seconds INT NOT NULL,
    cooldown_message TEXT DEFAULT NULL, 
    escalation_action VARCHAR(20) DEFAULT 'none', -- 'none' | 'dm_warning' | 'timeout' 
    escalation_threshold INT DEFAULT 3, -- Number of cooldown violations before escalation action is taken
    escalation_message TEXT DEFAULT NULL, -- Message to send when escalation action is triggered
    timeout_seconds INT DEFAULT 60,
    warning_retention_seconds INT DEFAULT 86400, -- retention default 24h
    UNIQUE(guild_id, module_name)
);

CREATE TABLE IF NOT EXISTS cooldown_usage (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id BIGINT NOT NULL,
    guild_id BIGINT NOT NULL,
    module_name VARCHAR(255) NOT NULL,
    used_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (guild_id) REFERENCES guilds(guild_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS cooldown_warnings (
    user_id BIGINT NOT NULL,
    guild_id BIGINT NOT NULL,
    module_name VARCHAR(255) NOT NULL,
    warning_count INT DEFAULT 1,
    last_warning_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CHECK (warning_count >= 0),
    FOREIGN KEY (guild_id) REFERENCES guilds(guild_id) ON DELETE CASCADE,
    PRIMARY KEY (user_id, guild_id, module_name)
);


--Feature modules
CREATE TABLE IF NOT EXISTS module_auto_responder (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    guild_id BIGINT NOT NULL,
    trigger VARCHAR(500) NOT NULL,
    response TEXT NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    match_mode VARCHAR(20) DEFAULT 'exact', -- exact, contains(for future)
    created_by BIGINT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (guild_id) REFERENCES guilds(guild_id) ON DELETE CASCADE
);





-- Create indices for better query performance
-- index for guilds and users
CREATE INDEX IF NOT EXISTS idx_guilds_created ON guilds(created_at);
CREATE INDEX IF NOT EXISTS idx_users_guild ON users(guild_id);
CREATE INDEX IF NOT EXISTS idx_module_config_guild ON module_config(guild_id);

-- index for language tables
CREATE INDEX IF NOT EXISTS idx_guild_translations_guild_lang ON guild_translations(guild_id, language);
CREATE INDEX IF NOT EXISTS idx_user_language_preferences_language ON user_language_preferences(language);

-- index for modules
    --cooldown manager
CREATE INDEX IF NOT EXISTS idx_cooldown_rules_guild_module
    ON cooldown_rules(guild_id, module_name);
CREATE INDEX IF NOT EXISTS idx_cooldown_usage_lookup
    ON cooldown_usage(guild_id, module_name, user_id, used_at);
CREATE INDEX IF NOT EXISTS idx_cooldown_warnings_lookup
    ON cooldown_warnings(guild_id, module_name, user_id);
    --auto responder
CREATE INDEX IF NOT EXISTS idx_auto_responder_guild ON module_auto_responder(guild_id);
CREATE INDEX IF NOT EXISTS idx_auto_responder_guild_trigger ON module_auto_responder(guild_id,trigger);
CREATE INDEX IF NOT EXISTS idx_auto_responder_active ON module_auto_responder(guild_id, is_active);
    


-- Timestamps update function (for updated_at auto-update)
CREATE OR REPLACE FUNCTION update_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Create triggers for auto-update timestamps

-- main config
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_trigger WHERE tgname = 'update_guilds_timestamp'
    ) THEN
        CREATE TRIGGER update_guilds_timestamp BEFORE UPDATE ON guilds
            FOR EACH ROW EXECUTE FUNCTION update_timestamp();
    END IF;
END;
$$;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_trigger WHERE tgname = 'update_users_timestamp'
    ) THEN
        CREATE TRIGGER update_users_timestamp BEFORE UPDATE ON users
            FOR EACH ROW EXECUTE FUNCTION update_timestamp();
    END IF;
END;
$$;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_trigger WHERE tgname = 'update_module_config_timestamp'
    ) THEN
        CREATE TRIGGER update_module_config_timestamp BEFORE UPDATE ON module_config
            FOR EACH ROW EXECUTE FUNCTION update_timestamp();
    END IF;
END;
$$;

--translations 
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_trigger WHERE tgname = 'update_guild_translations_timestamp'
    ) THEN
        CREATE TRIGGER update_guild_translations_timestamp BEFORE UPDATE ON guild_translations
            FOR EACH ROW EXECUTE FUNCTION update_timestamp();
    END IF;
END;
$$;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_trigger WHERE tgname = 'update_user_language_preferences_timestamp'
    ) THEN
        CREATE TRIGGER update_user_language_preferences_timestamp BEFORE UPDATE ON user_language_preferences
            FOR EACH ROW EXECUTE FUNCTION update_timestamp();
    END IF;
END;
$$;

-- modules
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_trigger WHERE tgname = 'update_module_auto_responder_timestamp'
    ) THEN
        CREATE TRIGGER update_module_auto_responder_timestamp BEFORE UPDATE ON module_auto_responder
            FOR EACH ROW EXECUTE FUNCTION update_timestamp();
    END IF;
END;
$$;