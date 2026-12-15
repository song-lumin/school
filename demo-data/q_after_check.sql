SELECT id, user_id, biz_type, title, created_at, is_read FROM sys_message ORDER BY id DESC LIMIT 6;
SELECT id, item_status, lost_recovered_at FROM found_item WHERE id = 20;
SELECT id, user_id, amount, change_type, reason, created_at FROM credit_log ORDER BY id DESC LIMIT 4;
