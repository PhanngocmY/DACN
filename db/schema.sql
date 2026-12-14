-- Lược đồ cơ sở dữ liệu PostgreSQL cho hệ thống mẫu CTĐT K6 (Keycloak, OPA, Cedar)
-- Nguồn dữ liệu duy nhất của ứng dụng (không lưu mật khẩu; danh tính nằm ở Keycloak).

CREATE TABLE IF NOT EXISTS khoa (
    ma VARCHAR(32) PRIMARY KEY,
    ten VARCHAR(255) NOT NULL
);

CREATE TABLE IF NOT EXISTS app_user (
    username VARCHAR(64) PRIMARY KEY,
    ho_ten VARCHAR(255) NOT NULL,
    role VARCHAR(32) NOT NULL CHECK (role IN ('giang_vien', 'sinh_vien')),
    khoa_ma VARCHAR(32) NOT NULL REFERENCES khoa(ma) ON UPDATE CASCADE
);

CREATE TABLE IF NOT EXISTS user_khoa_phu (
    username VARCHAR(64) NOT NULL REFERENCES app_user(username) ON DELETE CASCADE,
    khoa_ma VARCHAR(32) NOT NULL REFERENCES khoa(ma) ON UPDATE CASCADE,
    PRIMARY KEY (username, khoa_ma)
);

CREATE TABLE IF NOT EXISTS syllabus (
    id VARCHAR(64) PRIMARY KEY,
    khoa_ma VARCHAR(32) NOT NULL REFERENCES khoa(ma) ON UPDATE CASCADE,
    ten VARCHAR(255) NOT NULL,
    noi_dung TEXT NOT NULL DEFAULT '',
    updated_by VARCHAR(64),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS course (
    id VARCHAR(64) PRIMARY KEY,
    ten VARCHAR(255) NOT NULL,
    noi_dung TEXT NOT NULL DEFAULT '',
    updated_by VARCHAR(64),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS course_instructor (
    course_id VARCHAR(64) NOT NULL REFERENCES course(id) ON DELETE CASCADE,
    username VARCHAR(64) NOT NULL REFERENCES app_user(username) ON DELETE CASCADE,
    PRIMARY KEY (course_id, username)
);

CREATE TABLE IF NOT EXISTS enrollment (
    course_id VARCHAR(64) NOT NULL REFERENCES course(id) ON DELETE CASCADE,
    username VARCHAR(64) NOT NULL REFERENCES app_user(username) ON DELETE CASCADE,
    status VARCHAR(32) NOT NULL CHECK (status IN ('active', 'cancelled')),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (course_id, username)
);

CREATE TABLE IF NOT EXISTS decision_log (
    id BIGSERIAL PRIMARY KEY,
    ts TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    subject VARCHAR(64) NOT NULL,
    action VARCHAR(32) NOT NULL,
    resource_type VARCHAR(32) NOT NULL,
    resource_id VARCHAR(64) NOT NULL,
    decision VARCHAR(16) NOT NULL CHECK (decision IN ('allow', 'deny', 'error')),
    reason TEXT NOT NULL,
    engine VARCHAR(32) NOT NULL,
    latency_ms DOUBLE PRECISION NOT NULL,
    end_to_end_ms DOUBLE PRECISION,
    request_total_ms DOUBLE PRECISION,
    source VARCHAR(32) NOT NULL DEFAULT 'runner',
    purpose VARCHAR(32) NOT NULL DEFAULT 'app'
);

CREATE INDEX IF NOT EXISTS idx_decision_log_ts ON decision_log (ts DESC);
CREATE INDEX IF NOT EXISTS idx_decision_log_purpose ON decision_log (purpose);

CREATE TABLE IF NOT EXISTS benchmark_run (
    id BIGSERIAL PRIMARY KEY,
    started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    engine VARCHAR(32) NOT NULL,
    n INTEGER NOT NULL,
    warmup INTEGER NOT NULL,
    p50 DOUBLE PRECISION NOT NULL,
    p90 DOUBLE PRECISION NOT NULL,
    p95 DOUBLE PRECISION NOT NULL,
    p50_e2e DOUBLE PRECISION,
    p90_e2e DOUBLE PRECISION,
    p95_e2e DOUBLE PRECISION,
    mean_ms DOUBLE PRECISION,
    min_ms DOUBLE PRECISION,
    max_ms DOUBLE PRECISION,
    config_json JSONB NOT NULL DEFAULT '{}'::jsonb
);

CREATE INDEX IF NOT EXISTS idx_benchmark_run_started ON benchmark_run (started_at DESC);
