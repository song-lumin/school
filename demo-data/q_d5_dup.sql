SELECT id, title, user_id, LEFT(content, 40) AS c, created_at FROM sys_message
WHERE created_at >= NOW() - INTERVAL 12 MINUTE AND biz_type = 'DISPUTE' ORDER BY id DESC LIMIT 10;
SELECT 'dispute5' AS tag, id, status, credit_handled_at, handler_note FROM dispute WHERE id = 5;
