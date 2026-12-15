-- 结案验证后复位：工单5回到「待积分处置」，物品20回到「认领中」，删掉本次测试的 5 条推送
UPDATE dispute
SET status = 4, credit_actual_items = NULL, credit_handler_id = NULL,
    credit_handled_at = NULL, handler_note = NULL
WHERE id = 5;

UPDATE found_item SET item_status = 2 WHERE id = 20;

DELETE FROM sys_message WHERE id IN (647, 648, 649, 650, 651);

SELECT 'dispute5' AS tag, id, status, site_verdict, credit_handler_id, handler_note FROM dispute WHERE id = 5;
SELECT 'item20' AS tag, id, item_status FROM found_item WHERE id = 20;
SELECT 'd4-left' AS tag, status, COUNT(*) AS cnt FROM dispute GROUP BY status;
