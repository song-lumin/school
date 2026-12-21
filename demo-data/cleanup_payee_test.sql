DELETE FROM sys_message WHERE related_item_id = 9002;
DELETE FROM credit_log WHERE related_item_id = 9002;
UPDATE user SET credit_score = credit_score - 3 WHERE id = 4;
UPDATE user SET credit_score = credit_score - 1 WHERE id = 5;
DELETE FROM claim_apply WHERE item_id = 9002;
DELETE FROM found_item WHERE id = 9002;

SELECT u.id, u.real_name, u.credit_score, COALESCE(SUM(c.change_amount),0) AS log_sum,
       u.credit_score - COALESCE(SUM(c.change_amount),0) AS gap
FROM user u LEFT JOIN credit_log c ON c.user_id = u.id GROUP BY u.id, u.real_name, u.credit_score HAVING gap <> 0;
SELECT id, item_status, lost_recovered_at, taken_at FROM found_item WHERE id IN (20, 203, 21);
