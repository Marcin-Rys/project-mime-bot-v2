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


--cooldown manager
CREATE INDEX IF NOT EXISTS idx_cooldown_rules_guild_module
    ON cooldown_rules(guild_id, module_name);
CREATE INDEX IF NOT EXISTS idx_cooldown_usage_lookup
    ON cooldown_usage(guild_id, module_name, user_id, used_at);
CREATE INDEX IF NOT EXISTS idx_cooldown_warnings_lookup
    ON cooldown_warnings(guild_id, module_name, user_id);