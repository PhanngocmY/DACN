-- Cho phép ghi decision = 'error' vào bảng decision_log trên DB đã khởi tạo trước đó.
ALTER TABLE decision_log DROP CONSTRAINT IF EXISTS decision_log_decision_check;
ALTER TABLE decision_log
    ADD CONSTRAINT decision_log_decision_check CHECK (decision IN ('allow', 'deny', 'error'));
