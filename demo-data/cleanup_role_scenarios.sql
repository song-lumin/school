DELETE FROM sys_message WHERE related_item_id BETWEEN 9301 AND 9310;
DELETE FROM credit_log WHERE related_item_id BETWEEN 9301 AND 9310;
UPDATE user SET credit_score = credit_score - 3 WHERE id = 4;
UPDATE user SET credit_score = credit_score - 1 WHERE id = 5;
DELETE FROM claim_apply WHERE item_id BETWEEN 9301 AND 9310;
DELETE FROM found_item WHERE id BETWEEN 9301 AND 9310;
SELECT (SELECT COUNT(*) FROM found_item WHERE id BETWEEN 9301 AND 9310) AS items_left;
SELECT u.id, u.credit_score, COALESCE(SUM(c.change_amount),0) AS log_sum,
       u.credit_score - COALESCE(SUM(c.change_amount),0) AS gap
FROM user u LEFT JOIN credit_log c ON c.user_id = u.id
GROUP BY u.id, u.credit_score HAVING gap <> 0;
