--Hardening for cooldown rules and auto responder for search performance
 
 --cooldown rules: constraints

 DO $$
 BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'chk_cooldown_rules_limit_count_positive'
    ) THEN
        ALTER TABLE cooldown_rules
        ADD CONSTRAINT chk_cooldown_rules_limit_count_positive 
        CHECK (limit_count > 0);
    END IF;
END;
$$;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'chk_cooldown_rules_period_seconds_positive'
    ) THEN
        ALTER TABLE cooldown_rules
        ADD CONSTRAINT chk_cooldown_rules_period_seconds_positive
        CHECK (period_seconds > 0);
    END IF;
END;
$$;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'chk_cooldown_rules_timeout_non_negative'
    ) THEN
        ALTER TABLE cooldown_rules
            ADD CONSTRAINT chk_cooldown_rules_timeout_non_negative
            CHECK (timeout_seconds >= 0);
    END IF;
END;
$$;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'chk_cooldown_rules_escalation_threshold_non_negative'
    ) THEN
        ALTER TABLE cooldown_rules
            ADD CONSTRAINT chk_cooldown_rules_escalation_threshold_non_negative
            CHECK (escalation_threshold >= 0);
    END IF;
END;
$$;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'chk_cooldown_rules_warning_retention_non_negative'
    ) THEN
        ALTER TABLE cooldown_rules
            ADD CONSTRAINT chk_cooldown_rules_warning_retention_non_negative
            CHECK (warning_retention_seconds >= 0);
    END IF;
END;
$$;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'chk_cooldown_rules_escalation_action_allowed'
    ) THEN
        ALTER TABLE cooldown_rules
            ADD CONSTRAINT chk_cooldown_rules_escalation_action_allowed
            CHECK (escalation_action IN ('none', 'dm_warning', 'timeout'));
    END IF;
END;
$$;

-- auto_responder: functional partial index for case-insensitive exact match on active rows
CREATE INDEX IF NOT EXISTS idx_auto_responder_guild_lower_trigger_active
    ON module_auto_responder (guild_id, lower(trigger))
    WHERE is_active = TRUE;