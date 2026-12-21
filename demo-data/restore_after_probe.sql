DELETE FROM sys_message WHERE id IN (780, 781);
UPDATE found_item SET item_status = 8, takedown_reason = NULL, takedown_at = NULL, takedown_by = NULL WHERE id = 20;
UPDATE user SET credit_score = credit_score - 3 WHERE id = 4;

SELECT id, item_status, takedown_reason, taken_at FROM found_item WHERE id = 20;
SELECT u.id, u.credit_score, COALESCE(SUM(c.change_amount),0) AS log_sum,
       u.credit_score - COALESCE(SUM(c.change_amount),0) AS gap
FROM user u LEFT JOIN credit_log c ON c.user_id = u.id
GROUP BY u.id, u.credit_score HAVING gap <> 0;
