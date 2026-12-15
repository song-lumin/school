DELETE FROM sys_message WHERE related_item_id = 9001;
DELETE FROM claim_apply WHERE id = 9001;
DELETE FROM found_item WHERE id = 9001;
SELECT COUNT(*) AS leftover FROM found_item WHERE id = 9001;
