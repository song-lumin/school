DELETE FROM sys_message WHERE id BETWEEN 788 AND 793;
DELETE FROM credit_log WHERE id IN (769, 770);
UPDATE user SET credit_score = credit_score + 3 WHERE id = 13;
UPDATE user SET credit_score = credit_score + 1 WHERE id = 14;
UPDATE found_item SET item_status = 3, takedown_reason = NULL, takedown_at = NULL, takedown_by = NULL,
                      claimed_at = '2026-10-21 16:55:46'
WHERE id = 13;
UPDATE dispute SET status = 0, handle_result = NULL, handler_note = NULL, handler_id = NULL, handled_at = NULL
WHERE id = 3;

SELECT id, status, handle_result, handled_at FROM dispute WHERE id = 3;
SELECT id, item_status, claimed_at FROM found_item WHERE id = 13;
SELECT u.id, u.credit_score, COALESCE(SUM(c.change_amount),0) AS log_sum,
       u.credit_score - COALESCE(SUM(c.change_amount),0) AS gap
FROM user u LEFT JOIN credit_log c ON c.user_id = u.id
GROUP BY u.id, u.credit_score HAVING gap <> 0;
