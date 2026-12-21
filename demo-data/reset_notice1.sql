UPDATE lost_notice
SET status = 0, takedown_reason = NULL, takedown_at = NULL, takedown_by = NULL,
    appeal_status = 0, appeal_reason = NULL, appeal_at = NULL
WHERE id = 1;

SELECT id, title, status, takedown_reason FROM lost_notice ORDER BY id;
