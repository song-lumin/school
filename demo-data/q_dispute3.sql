SELECT id, dispute_type, status, handle_result, handler_note, handled_at FROM dispute WHERE id = 3;
SELECT id, item_status, takedown_reason, lost_at, claimed_at FROM found_item WHERE id = 13;
SELECT id, user_id, change_amount, operation_type, reason, created_at FROM credit_log
WHERE related_item_id = 13 AND created_at >= '2026-12-10 11:00:00' ORDER BY id;
SELECT id, user_id, title, created_at FROM sys_message WHERE related_item_id = 13 AND created_at >= '2026-12-10 11:00:00' ORDER BY id;
