SELECT id, status, site_verdict, site_dispose, credit_actual_items, credit_handler_id,
       credit_handled_at, handler_note FROM dispute WHERE id = 5\G
SELECT id, item_status FROM found_item WHERE id = 20;
SELECT id, title, user_id, LEFT(content, 60) AS c, created_at FROM sys_message
WHERE created_at >= NOW() - INTERVAL 15 MINUTE AND biz_type = 'DISPUTE' ORDER BY id DESC LIMIT 8;
