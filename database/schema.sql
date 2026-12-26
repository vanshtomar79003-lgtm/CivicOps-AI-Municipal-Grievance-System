-- Project 19: AI-Based Municipal Civic Grievance Operations System
-- PostgreSQL 16 Schema (11 core connected tables + chat_sessions for persistent conversation memory)
-- NOTE: Unofficial educational/demo prototype. Contains no real citizen data.

CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(180) NOT NULL UNIQUE,
    phone VARCHAR(20),
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'citizen' CHECK (role IN ('citizen', 'officer', 'admin')),
    ward VARCHAR(80),
    preferred_language VARCHAR(10) NOT NULL DEFAULT 'en',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS departments (
    id SERIAL PRIMARY KEY,
    name VARCHAR(120) NOT NULL UNIQUE,
    code VARCHAR(30) NOT NULL UNIQUE,
    description TEXT NOT NULL,
    categories_handled JSONB NOT NULL DEFAULT '[]'::jsonb,
    default_sla_hours INTEGER NOT NULL DEFAULT 72,
    contact_email VARCHAR(180),
    contact_phone VARCHAR(40),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS officers (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    department_id INTEGER NOT NULL REFERENCES departments(id) ON DELETE RESTRICT,
    badge_number VARCHAR(40) NOT NULL UNIQUE,
    designation VARCHAR(100) NOT NULL,
    assigned_ward VARCHAR(80),
    is_available BOOLEAN NOT NULL DEFAULT TRUE,
    active_load INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS complaints (
    id SERIAL PRIMARY KEY,
    complaint_code VARCHAR(32) NOT NULL UNIQUE,
    citizen_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    title VARCHAR(200) NOT NULL,
    description TEXT NOT NULL,
    redacted_description TEXT NOT NULL,
    pii_warning BOOLEAN NOT NULL DEFAULT FALSE,
    language VARCHAR(10) NOT NULL DEFAULT 'en',
    category VARCHAR(40) NOT NULL DEFAULT 'other',
    ai_suggested_category VARCHAR(40),
    ai_confidence DOUBLE PRECISION DEFAULT 0.0,
    location_text VARCHAR(255) NOT NULL,
    ward VARCHAR(80),
    landmark VARCHAR(180),
    latitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION,
    image_path VARCHAR(255),
    department_id INTEGER REFERENCES departments(id) ON DELETE SET NULL,
    priority VARCHAR(20) NOT NULL DEFAULT 'medium' CHECK (priority IN ('low', 'medium', 'high', 'critical')),
    sla_hours INTEGER NOT NULL DEFAULT 72,
    sla_deadline TIMESTAMP WITH TIME ZONE,
    status VARCHAR(30) NOT NULL DEFAULT 'submitted' CHECK (status IN (
        'submitted', 'under_review', 'assigned', 'in_progress',
        'pending_info', 'escalated', 'resolved', 'rejected', 'duplicate'
    )),
    is_duplicate BOOLEAN NOT NULL DEFAULT FALSE,
    duplicate_of_id INTEGER REFERENCES complaints(id) ON DELETE SET NULL,
    human_approval_required BOOLEAN NOT NULL DEFAULT FALSE,
    human_approval_status VARCHAR(20) NOT NULL DEFAULT 'not_required' CHECK (
        human_approval_status IN ('not_required', 'pending', 'approved', 'overridden')
    ),
    human_approval_reason TEXT,
    ai_explanation TEXT,
    ai_mode VARCHAR(20) NOT NULL DEFAULT 'simulated',
    escalation_level INTEGER NOT NULL DEFAULT 0,
    is_demo_data BOOLEAN NOT NULL DEFAULT FALSE,
    resolution_notes TEXT,
    resolved_by_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    resolved_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS assignments (
    id SERIAL PRIMARY KEY,
    complaint_id INTEGER NOT NULL REFERENCES complaints(id) ON DELETE CASCADE,
    department_id INTEGER NOT NULL REFERENCES departments(id) ON DELETE RESTRICT,
    officer_id INTEGER REFERENCES officers(id) ON DELETE SET NULL,
    assigned_by_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    notes TEXT,
    is_current BOOLEAN NOT NULL DEFAULT TRUE,
    assigned_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS complaint_status_history (
    id SERIAL PRIMARY KEY,
    complaint_id INTEGER NOT NULL REFERENCES complaints(id) ON DELETE CASCADE,
    old_status VARCHAR(30),
    new_status VARCHAR(30) NOT NULL,
    changed_by_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    changed_by_role VARCHAR(30) NOT NULL DEFAULT 'system',
    remarks TEXT,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS duplicate_complaints (
    id SERIAL PRIMARY KEY,
    complaint_id INTEGER NOT NULL REFERENCES complaints(id) ON DELETE CASCADE,
    original_complaint_id INTEGER NOT NULL REFERENCES complaints(id) ON DELETE CASCADE,
    similarity_score DOUBLE PRECISION NOT NULL,
    reason TEXT,
    review_status VARCHAR(20) NOT NULL DEFAULT 'pending' CHECK (
        review_status IN ('pending', 'confirmed', 'rejected')
    ),
    reviewed_by_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    reviewed_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS feedback (
    id SERIAL PRIMARY KEY,
    complaint_id INTEGER NOT NULL UNIQUE REFERENCES complaints(id) ON DELETE CASCADE,
    citizen_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    rating INTEGER NOT NULL CHECK (rating >= 1 AND rating <= 5),
    comment TEXT,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS notifications (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    complaint_id INTEGER REFERENCES complaints(id) ON DELETE CASCADE,
    title VARCHAR(160) NOT NULL,
    message TEXT NOT NULL,
    notif_type VARCHAR(30) NOT NULL DEFAULT 'status',
    is_read BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS ai_agent_logs (
    id SERIAL PRIMARY KEY,
    complaint_id INTEGER REFERENCES complaints(id) ON DELETE CASCADE,
    session_id VARCHAR(80),
    agent_name VARCHAR(80) NOT NULL,
    step_order INTEGER NOT NULL DEFAULT 1,
    input_summary TEXT,
    output_json JSONB,
    explanation TEXT,
    tool_calls JSONB,
    rag_sources JSONB,
    ai_mode VARCHAR(20) NOT NULL DEFAULT 'simulated',
    latency_ms INTEGER NOT NULL DEFAULT 0,
    status VARCHAR(20) NOT NULL DEFAULT 'success',
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS knowledge_documents (
    id SERIAL PRIMARY KEY,
    title VARCHAR(200) NOT NULL,
    doc_type VARCHAR(40) NOT NULL,
    department_code VARCHAR(30),
    content TEXT NOT NULL,
    tags JSONB NOT NULL DEFAULT '[]'::jsonb,
    version VARCHAR(20) NOT NULL DEFAULT '1.0',
    last_verified_date VARCHAR(20),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS chat_sessions (
    id SERIAL PRIMARY KEY,
    session_id VARCHAR(80) NOT NULL UNIQUE,
    user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    language VARCHAR(10) NOT NULL DEFAULT 'en',
    messages JSONB NOT NULL DEFAULT '[]'::jsonb,
    draft_state JSONB NOT NULL DEFAULT '{}'::jsonb,
    submitted_complaint_code VARCHAR(32),
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_complaints_code ON complaints(complaint_code);
CREATE INDEX IF NOT EXISTS idx_complaints_status ON complaints(status);
CREATE INDEX IF NOT EXISTS idx_complaints_category ON complaints(category);
CREATE INDEX IF NOT EXISTS idx_complaints_priority ON complaints(priority);
CREATE INDEX IF NOT EXISTS idx_complaints_citizen ON complaints(citizen_id);
CREATE INDEX IF NOT EXISTS idx_complaints_department ON complaints(department_id);
CREATE INDEX IF NOT EXISTS idx_notifications_user_unread ON notifications(user_id, is_read);
CREATE INDEX IF NOT EXISTS idx_agent_logs_complaint ON ai_agent_logs(complaint_id);
CREATE INDEX IF NOT EXISTS idx_duplicate_review ON duplicate_complaints(review_status);
