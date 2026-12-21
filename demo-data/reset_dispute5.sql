-- 把刚才实测用的工单 5 复位成「待积分处置」，恢复物品找回时间，清掉测试产生的 3 条站内信
UPDATE dispute SET status = 4, handler_id = NULL, handler_note = NULL, handled_at = NULL,
                   credit_actual_items = NULL, credit_handler_id = NULL, credit_handled_at = NULL
WHERE id = 5;
UPDATE found_item SET lost_recovered_at = '2026-11-20 11:54:22' WHERE id = 20;
DELETE FROM sys_message WHERE id IN (744, 745, 746);
SELECT id, status, credit_actual_items, credit_handled_at FROM dispute WHERE id = 5;
SELECT id, item_status, lost_recovered_at FROM found_item WHERE id = 20;
SELECT COUNT(*) AS unread FROM sys_message WHERE is_read = 0;
