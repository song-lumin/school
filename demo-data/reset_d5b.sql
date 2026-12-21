-- 还原到「站点已提交NF_STOLEN结论、物品已转丢失、管理员尚未结案」的真实形态
UPDATE dispute SET status = 4, credit_actual_items = NULL, credit_handler_id = NULL,
       credit_handled_at = NULL, handler_note = NULL WHERE id = 5;
UPDATE found_item SET item_status = 8 WHERE id = 20;
DELETE FROM sys_message WHERE id BETWEEN 652 AND 656;
SELECT 'ready' AS tag, id, status FROM dispute WHERE id = 5;
SELECT 'item20' AS tag, id, item_status FROM found_item WHERE id = 20;
