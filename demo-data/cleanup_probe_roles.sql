-- 清理本轮探针产生的数据
DELETE FROM sys_message WHERE related_item_id IN (9305, 9306);
DELETE FROM credit_log WHERE related_item_id IN (9305, 9306);
DELETE FROM hand_in_log WHERE item_id IN (9305, 9306);
DELETE FROM claim_apply WHERE item_id = 8 AND claimer_id = 6;
DELETE FROM found_item WHERE id IN (9305, 9306);
DELETE FROM report_log WHERE reporter_id = 6 AND item_id IN (6, 8) AND description LIKE '探针%';

SELECT (SELECT COUNT(*) FROM found_item WHERE id IN (9305, 9306)) AS items_left,
       (SELECT COUNT(*) FROM claim_apply WHERE item_id = 8 AND claimer_id = 6) AS apply_left,
       (SELECT COUNT(*) FROM report_log WHERE description LIKE '探针%') AS report_left;
SELECT id, item_status, actual_founder_id FROM found_item WHERE id IN (8, 20, 21, 203);
SELECT u.id, u.credit_score, COALESCE(SUM(c.change_amount),0) AS log_sum,
       u.credit_score - COALESCE(SUM(c.change_amount),0) AS gap
FROM user u LEFT JOIN credit_log c ON c.user_id = u.id
GROUP BY u.id, u.credit_score HAVING gap <> 0;
