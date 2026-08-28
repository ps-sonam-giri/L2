-- ============================================================
-- EduPilot AI – Migration 004: Approval Requests Schema
-- Run with: psql -U edupilot -d edupilot_db -f 004_approval_requests.sql
-- ============================================================

CREATE TABLE IF NOT EXISTS approval_requests (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    session_id  VARCHAR(255),
    action      VARCHAR(100) NOT NULL,
    arguments   JSONB NOT NULL DEFAULT '{}'::jsonb,
    status      VARCHAR(50) NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING', 'APPROVED', 'DENIED', 'EXPIRED', 'CONSUMED', 'FAILED')),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at  TIMESTAMPTZ NOT NULL DEFAULT (NOW() + INTERVAL '24 hours'),
    approved_at TIMESTAMPTZ,
    approved_by VARCHAR(255),
    consumed_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_approval_requests_user_id ON approval_requests(user_id);
CREATE INDEX IF NOT EXISTS idx_approval_requests_status ON approval_requests(status);

-- Down Migration (Rollback)
-- DROP INDEX IF EXISTS idx_approval_requests_status;
-- DROP INDEX IF EXISTS idx_approval_requests_user_id;
-- DROP TABLE IF EXISTS approval_requests;
