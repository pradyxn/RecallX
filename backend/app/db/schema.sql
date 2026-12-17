
PRAGMA foreign_keys = ON;

-- 1. Companies
CREATE TABLE IF NOT EXISTS companies (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT NOT NULL
);

-- 2. Incidents
CREATE TABLE IF NOT EXISTS incidents (
    id TEXT PRIMARY KEY,
    company_id TEXT NOT NULL,
    title TEXT NOT NULL,
    service_name TEXT NOT NULL,
    environment TEXT NOT NULL,
    source_type TEXT NOT NULL
        CHECK (source_type IN ('manual', 'upload')),
    sanitized_content TEXT NOT NULL,
    created_at TEXT NOT NULL,
    status TEXT NOT NULL
        CHECK (status IN (
            'submitted', 'investigated', 'resolved', 'unresolved'
        )),
    category TEXT,
    severity TEXT
        CHECK (
            severity IS NULL OR
            severity IN ('critical', 'high', 'medium', 'low')
        ),
    possible_causes TEXT NOT NULL DEFAULT '[]',
    investigation_steps TEXT NOT NULL DEFAULT '[]',
    root_cause_status TEXT NOT NULL DEFAULT 'unconfirmed'
        CHECK (root_cause_status IN ('unconfirmed', 'confirmed')),
    confirmed_root_cause TEXT,
    resolution TEXT,
    memory_enabled INTEGER
        CHECK (memory_enabled IS NULL OR memory_enabled IN (0, 1)),

    FOREIGN KEY (company_id) REFERENCES companies(id)
);

-- 3. Recommendations
CREATE TABLE IF NOT EXISTS recommendations (
    id TEXT PRIMARY KEY,
    incident_id TEXT NOT NULL,
    title TEXT NOT NULL,
    action TEXT NOT NULL,
    rationale TEXT NOT NULL,
    source_memory_ids TEXT NOT NULL DEFAULT '[]',
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN (
            'pending',
            'confirmed_success',
            'rejected',
            'attempted_failed',
            'modified',
            'not_investigated'
        )),
    created_at TEXT NOT NULL,

    FOREIGN KEY (incident_id)
        REFERENCES incidents(id) ON DELETE CASCADE
);

-- 4. Engineer feedback
CREATE TABLE IF NOT EXISTS feedback (
    id TEXT PRIMARY KEY,
    incident_id TEXT NOT NULL,
    recommendation_id TEXT,
    outcome TEXT NOT NULL
        CHECK (outcome IN (
            'confirmed_success',
            'rejected',
            'attempted_failed',
            'modified',
            'not_investigated'
        )),
    reason TEXT,
    confirmed_root_cause TEXT,
    resolution TEXT,
    modified_recommendation TEXT,
    created_at TEXT NOT NULL,
    memory_retention_status TEXT NOT NULL DEFAULT 'pending'
        CHECK (memory_retention_status IN (
            'pending', 'retained', 'failed'
        )),

    FOREIGN KEY (incident_id)
        REFERENCES incidents(id) ON DELETE CASCADE,

    FOREIGN KEY (recommendation_id)
        REFERENCES recommendations(id) ON DELETE SET NULL
);

-- Useful indexes for retrieving incident history
CREATE INDEX IF NOT EXISTS idx_incidents_company
ON incidents(company_id, created_at);

CREATE INDEX IF NOT EXISTS idx_recommendations_incident
ON recommendations(incident_id);

CREATE INDEX IF NOT EXISTS idx_feedback_incident
ON feedback(incident_id);
