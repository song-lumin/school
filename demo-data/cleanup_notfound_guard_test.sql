DELETE FROM sys_message WHERE related_item_id = 9101;
DELETE FROM credit_log WHERE related_item_id = 9101;
DELETE FROM dispute WHERE id = 9101;
DELETE FROM claim_apply WHERE item_id = 9101;
DELETE FROM found_item WHERE id = 9101;
SELECT (SELECT COUNT(*) FROM found_item WHERE id = 9101) AS item_left,
       (SELECT COUNT(*) FROM dispute WHERE id = 9101) AS dispute_left;
SELECT id, item_status FROM found_item WHERE id IN (13, 20, 21, 203);
