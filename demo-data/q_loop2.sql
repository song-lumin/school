SELECT user_id, operation_type, change_amount, related_item_id, reason FROM credit_log WHERE related_item_id=222 ORDER BY id;
SELECT user_id, title FROM sys_message WHERE related_item_id=221 AND biz_type='RETURN' ORDER BY id;
SELECT user_id, title FROM sys_message WHERE related_item_id=222 ORDER BY id;
