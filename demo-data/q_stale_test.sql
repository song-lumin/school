SELECT id, item_status, claimed_at FROM found_item WHERE id = 9001;
SELECT id, apply_status, reject_reason FROM claim_apply WHERE id = 9001;
SELECT id, user_id, title, related_item_id FROM sys_message WHERE related_item_id = 9001;
