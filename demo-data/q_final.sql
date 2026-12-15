SELECT 'item' AS t, COUNT(*) AS n FROM found_item
UNION ALL SELECT 'apply', COUNT(*) FROM claim_apply
UNION ALL SELECT 'dispute', COUNT(*) FROM dispute
UNION ALL SELECT 'credit', COUNT(*) FROM credit_log
UNION ALL SELECT 'msg', COUNT(*) FROM sys_message
UNION ALL SELECT 'chat', COUNT(*) FROM chat_message
UNION ALL SELECT 'camera', COUNT(*) FROM camera_log
UNION ALL SELECT 'report', COUNT(*) FROM report_log
UNION ALL SELECT 'notice', COUNT(*) FROM lost_notice;

SELECT '=== dispute matrix ===' AS x;
SELECT id, dispute_type AS type, status, COALESCE(site_verdict, '-') AS verdict,
       COALESCE(site_dispose, '-') AS dispose, need_review AS nr, site_unresponsive AS ur, point_remind_count AS rm
FROM dispute WHERE id >= 200 OR id IN (1,2,3,4,5,6,102,103,904,906) ORDER BY id;
