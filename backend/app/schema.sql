-- Portfolio database schema (SQLite)
-- Uses foreign keys, timestamps, and check constraints where SQLite supports them.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS admin_users (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    email           TEXT NOT NULL UNIQUE,
    password_hash   TEXT NOT NULL,
    name            TEXT NOT NULL DEFAULT 'Admin',
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS profile (
    id              INTEGER PRIMARY KEY CHECK (id = 1),  -- singleton row
    full_name       TEXT NOT NULL,
    role_title      TEXT NOT NULL,
    tagline         TEXT,
    bio             TEXT,
    location        TEXT,
    email           TEXT,
    linkedin_url    TEXT,
    github_url      TEXT,
    avatar_url      TEXT,
    resume_url      TEXT,
    years_experience INTEGER DEFAULT 0,
    available_for_work INTEGER NOT NULL DEFAULT 1,   -- boolean 0/1
    updated_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS skills (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    category        TEXT NOT NULL,             -- e.g. "Frontend", "AI-Augmented Dev"
    name            TEXT NOT NULL,
    proficiency     INTEGER NOT NULL CHECK (proficiency BETWEEN 0 AND 100),
    display_order   INTEGER NOT NULL DEFAULT 0,
    created_at      TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS projects (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    title           TEXT NOT NULL,
    slug            TEXT NOT NULL UNIQUE,
    summary         TEXT NOT NULL,              -- one-line pitch
    problem         TEXT,
    solution        TEXT,
    features        TEXT,                       -- newline separated
    architecture    TEXT,
    challenges      TEXT,
    results         TEXT,
    tech_stack      TEXT,                       -- comma separated tags
    category        TEXT NOT NULL DEFAULT 'Web App',
    live_url        TEXT,
    github_url      TEXT,
    image_url       TEXT,
    featured        INTEGER NOT NULL DEFAULT 0, -- boolean 0/1
    is_published    INTEGER NOT NULL DEFAULT 1, -- boolean 0/1: 0 = draft, hidden from public
    display_order   INTEGER NOT NULL DEFAULT 0,
    created_at      TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS experience (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    title           TEXT NOT NULL,
    organization    TEXT NOT NULL,
    date_label      TEXT NOT NULL,              -- free text, e.g. "Jun - Jul 2026"
    start_date      TEXT,                       -- ISO date, optional, for sorting
    end_date        TEXT,
    highlights      TEXT,                       -- newline separated bullet points
    is_placeholder  INTEGER NOT NULL DEFAULT 0,
    display_order   INTEGER NOT NULL DEFAULT 0,
    created_at      TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS certificates (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    title           TEXT NOT NULL,
    issuer          TEXT NOT NULL,
    description     TEXT,
    cert_number     TEXT,
    issue_date      TEXT,
    security_code   TEXT,
    verify_url      TEXT,
    pillars         TEXT,                       -- comma separated
    image_url       TEXT,
    display_order   INTEGER NOT NULL DEFAULT 0,
    created_at      TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS contact_messages (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT NOT NULL,
    email           TEXT NOT NULL,
    message         TEXT NOT NULL,
    is_read         INTEGER NOT NULL DEFAULT 0,
    ip_address      TEXT,
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_projects_order ON projects(display_order);
CREATE INDEX IF NOT EXISTS idx_skills_order ON skills(display_order);
CREATE INDEX IF NOT EXISTS idx_experience_order ON experience(display_order);
CREATE INDEX IF NOT EXISTS idx_certificates_order ON certificates(display_order);
CREATE INDEX IF NOT EXISTS idx_messages_created ON contact_messages(created_at);
