SELECT '=== credit sum vs user score ===' AS x;
SELECT u.id, u.username, u.credit_score, COALESCE(SUM(c.change_amount),0) AS log_sum, u.misclaim_count,
       COALESCE(SUM(CASE WHEN c.operation_type='MISCLAIM_COUNT' THEN 1 ELSE 0 END),0) AS misclaim_logs
FROM user u LEFT JOIN credit_log c ON c.user_id=u.id
GROUP BY u.id, u.username, u.credit_score, u.misclaim_count ORDER BY u.id;

SELECT '=== lost_notice ===' AS x;
SELECT id, user_id, title, notice_status, DATE(created_at) AS c FROM lost_notice ORDER BY id;

SELECT '=== hand_in_log tail ===' AS x;
SELECT * FROM hand_in_log ORDER BY id DESC LIMIT 3;

SELECT '=== sys_message maxid / user dist ===' AS x;
SELECT MAX(id) AS max_id FROM sys_message;
SELECT user_id, COUNT(*) AS n, SUM(is_read=0) AS unread FROM sys_message GROUP BY user_id ORDER BY user_id;
