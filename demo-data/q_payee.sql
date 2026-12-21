SELECT user_id, change_amount, operation_type, reason FROM credit_log WHERE related_item_id = 9002;
SELECT user_id, title FROM sys_message WHERE related_item_id = 9002 ORDER BY id;
SELECT id, taken_at, taken_by, item_status FROM found_item WHERE id = 9002;
