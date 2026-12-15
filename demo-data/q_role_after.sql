SELECT id, title, founder_id, item_status, found_time, drop_point_id, published_at
FROM found_item WHERE title LIKE '【测试】%' OR id BETWEEN 9301 AND 9310 ORDER BY id;
SELECT id, item_id, claimer_id, apply_status FROM claim_apply WHERE item_id BETWEEN 9301 AND 9310 ORDER BY id;
SELECT id, user_id, change_amount, operation_type, related_item_id FROM credit_log WHERE related_item_id BETWEEN 9301 AND 9310;
SELECT id, user_id, title, related_item_id FROM sys_message WHERE related_item_id BETWEEN 9301 AND 9310;
SELECT id, item_id, reporter_id, status FROM report_log WHERE item_id = 6 ORDER BY id DESC LIMIT 3;
