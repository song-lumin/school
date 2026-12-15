-- 最终复位：工单5回到待积分处置，物品20回到认领中，删掉本次验证的 3 条推送
UPDATE dispute SET status = 4, credit_actual_items = NULL, credit_handler_id = NULL,
       credit_handled_at = NULL, handler_note = NULL WHERE id = 5;
UPDATE found_item SET item_status = 2 WHERE id = 20;
DELETE FROM sys_message WHERE id IN (657, 658, 659);

SELECT 'final' AS tag, id, status, handler_note FROM dispute WHERE id = 5;
SELECT 'item20' AS tag, id, item_status FROM found_item WHERE id = 20;
SELECT status, COUNT(*) AS cnt FROM dispute GROUP BY status;
