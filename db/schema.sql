-- My Janma Patrika database schema, draft 0.1.0 (PostgreSQL).
-- STATUS. Draft. Not yet applied to a live database or covered by tests.
-- Phase 2 tables are complete. Later phase tables are outlines.

CREATE TABLE app_user (
    user_id         UUID PRIMARY KEY,
    email           TEXT UNIQUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE birth_location (
    location_id     UUID PRIMARY KEY,
    display_name    TEXT NOT NULL,
    latitude        DOUBLE PRECISION NOT NULL CHECK (latitude > -90 AND latitude < 90),
    longitude       DOUBLE PRECISION NOT NULL CHECK (longitude >= -180 AND longitude <= 180),
    timezone_id     TEXT NOT NULL,
    source          TEXT NOT NULL,          -- geonames_offline, user_entered
    source_id       TEXT,
    confirmed_by_user BOOLEAN NOT NULL DEFAULT FALSE
);

-- The user's original input. Never overwritten. Corrections create a new row.
CREATE TABLE birth_profile (
    profile_id      UUID PRIMARY KEY,
    user_id         UUID NOT NULL REFERENCES app_user,
    label           TEXT,
    birth_date      DATE NOT NULL,
    birth_time      TIME NOT NULL,
    fold            SMALLINT CHECK (fold IN (0, 1)),
    location_id     UUID NOT NULL REFERENCES birth_location,
    supersedes      UUID REFERENCES birth_profile,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE calculation_config (
    config_id       UUID PRIMARY KEY,
    tradition       TEXT NOT NULL,
    zodiac          TEXT NOT NULL,
    ayanamsha       TEXT NOT NULL,
    node_type       TEXT NOT NULL,
    house_system    TEXT NOT NULL,
    position_type   TEXT NOT NULL,
    dasha_year_days NUMERIC(8,4) NOT NULL,
    UNIQUE (tradition, zodiac, ayanamsha, node_type, house_system, position_type, dasha_year_days)
);

-- Immutable. A recalculation inserts a new run.
CREATE TABLE calculation_run (
    run_id              UUID PRIMARY KEY,
    profile_id          UUID NOT NULL REFERENCES birth_profile,
    config_id           UUID NOT NULL REFERENCES calculation_config,
    fingerprint         CHAR(64) NOT NULL,
    software_version    TEXT NOT NULL,
    ephemeris_engine    TEXT NOT NULL,
    ephemeris_version   TEXT NOT NULL,
    ephemeris_model     TEXT NOT NULL,
    utc_timestamp       TIMESTAMPTZ NOT NULL,
    utc_offset_seconds  INTEGER NOT NULL,
    julian_day_ut       DOUBLE PRECISION NOT NULL,
    julian_day_tt       DOUBLE PRECISION NOT NULL,
    delta_t_seconds     DOUBLE PRECISION NOT NULL,
    ayanamsha_degrees   DOUBLE PRECISION NOT NULL,
    ayanamsha_mean_degrees DOUBLE PRECISION NOT NULL,
    warnings            JSONB NOT NULL DEFAULT '[]',
    user_confirmed_at   TIMESTAMPTZ,
    calculated_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX calculation_run_fingerprint ON calculation_run (fingerprint);

CREATE TABLE planetary_position (
    run_id          UUID NOT NULL REFERENCES calculation_run,
    point           TEXT NOT NULL,          -- Lagna, Sun, Moon ... Ketu
    longitude       DOUBLE PRECISION NOT NULL,
    tropical_longitude DOUBLE PRECISION NOT NULL,
    latitude        DOUBLE PRECISION,
    speed           DOUBLE PRECISION,
    retrograde      BOOLEAN,
    rashi_number    SMALLINT NOT NULL CHECK (rashi_number BETWEEN 1 AND 12),
    nakshatra_number SMALLINT NOT NULL CHECK (nakshatra_number BETWEEN 1 AND 27),
    pada            SMALLINT NOT NULL CHECK (pada BETWEEN 1 AND 4),
    house           SMALLINT NOT NULL CHECK (house BETWEEN 1 AND 12),
    PRIMARY KEY (run_id, point)
);

-- Outlines for later phases ------------------------------------------------

CREATE TABLE divisional_chart (            -- Phase 3
    run_id UUID NOT NULL REFERENCES calculation_run,
    varga SMALLINT NOT NULL, point TEXT NOT NULL, rashi_number SMALLINT NOT NULL,
    method TEXT NOT NULL,
    PRIMARY KEY (run_id, varga, point)
);

CREATE TABLE dasha_period (                -- Phase 4
    run_id UUID NOT NULL REFERENCES calculation_run,
    level SMALLINT NOT NULL CHECK (level BETWEEN 1 AND 3),
    maha_lord TEXT NOT NULL, antar_lord TEXT, pratyantar_lord TEXT,
    starts_at TIMESTAMPTZ NOT NULL, ends_at TIMESTAMPTZ NOT NULL,
    CHECK (ends_at > starts_at)
);

CREATE TABLE classical_source (            -- Phase 5
    source_id UUID PRIMARY KEY, title TEXT NOT NULL, author TEXT, edition TEXT,
    translator TEXT, category TEXT NOT NULL, copyright_status TEXT NOT NULL
);

CREATE TABLE source_passage (
    passage_id UUID PRIMARY KEY, source_id UUID NOT NULL REFERENCES classical_source,
    chapter TEXT, verse TEXT, original_text TEXT, transliteration TEXT, translation TEXT,
    verification_status TEXT NOT NULL CHECK (verification_status IN ('verified','unverified','disputed')),
    reviewer TEXT, reviewed_on DATE
);

CREATE TABLE astrological_rule (
    rule_id TEXT PRIMARY KEY, kind TEXT NOT NULL, tradition TEXT NOT NULL,
    conditions JSONB NOT NULL, result_text TEXT NOT NULL,
    passage_id UUID REFERENCES source_passage,
    verification_status TEXT NOT NULL CHECK (verification_status IN ('verified','unverified','disputed'))
);

CREATE TABLE chart_evidence (              -- Phase 6
    evidence_id UUID PRIMARY KEY, run_id UUID NOT NULL REFERENCES calculation_run,
    rule_id TEXT REFERENCES astrological_rule, facts JSONB NOT NULL, polarity TEXT NOT NULL
);

CREATE TABLE interpretation (
    interpretation_id UUID PRIMARY KEY, run_id UUID NOT NULL REFERENCES calculation_run,
    life_area TEXT NOT NULL, support_category TEXT NOT NULL, body JSONB NOT NULL,
    evidence_ids UUID[] NOT NULL, verifier_passed BOOLEAN NOT NULL, created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE conversation (                -- Phase 7
    conversation_id UUID PRIMARY KEY, user_id UUID NOT NULL REFERENCES app_user,
    run_id UUID NOT NULL REFERENCES calculation_run, created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE conversation_message (
    message_id UUID PRIMARY KEY, conversation_id UUID NOT NULL REFERENCES conversation,
    role TEXT NOT NULL, content TEXT NOT NULL, evidence_ids UUID[], created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE user_feedback (
    feedback_id UUID PRIMARY KEY, message_id UUID REFERENCES conversation_message,
    run_id UUID REFERENCES calculation_run, kind TEXT NOT NULL, body TEXT, created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE expert_review (               -- Phase 9
    review_id UUID PRIMARY KEY, reviewer TEXT NOT NULL, subject_type TEXT NOT NULL,
    subject_id TEXT NOT NULL, verdict TEXT NOT NULL, notes TEXT, reviewed_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE validation_test_result (
    result_id UUID PRIMARY KEY, software_version TEXT NOT NULL, suite TEXT NOT NULL,
    passed INTEGER NOT NULL, failed INTEGER NOT NULL, skipped INTEGER NOT NULL, run_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
