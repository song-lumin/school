SELECT '=== dispute status x type ===' AS x;
SELECT status, dispute_type, COUNT(*) AS n FROM dispute GROUP BY status, dispute_type ORDER BY status, dispute_type;

SELECT '=== site verdict coverage ===' AS x;
SELECT COALESCE(site_verdict,'(待核)') AS verdict, COALESCE(site_dispose,'-') AS dispose, COUNT(*) AS n
FROM dispute GROUP BY site_verdict, site_dispose ORDER BY n DESC;

SELECT '=== flags ===' AS x;
SELECT SUM(need_review) AS need_review, SUM(site_unresponsive) AS unresponsive, SUM(point_remind_count>0) AS reminded,
       SUM(status=4) AS pending_credit, SUM(status=3) AS in_progress, SUM(status=0) AS unhandled FROM dispute;

SELECT '=== item status ===' AS x;
SELECT item_status, COUNT(*) AS n FROM found_item GROUP BY item_status ORDER BY item_status;

SELECT '=== apply status ===' AS x;
SELECT apply_status, COUNT(*) AS n FROM claim_apply GROUP BY apply_status ORDER BY apply_status;

SELECT '=== totals ===' AS x;
SELECT 'item' AS t, COUNT(*) AS n FROM found_item UNION ALL
SELECT 'apply', COUNT(*) FROM claim_apply UNION ALL
SELECT 'dispute', COUNT(*) FROM dispute UNION ALL
SELECT 'credit', COUNT(*) FROM credit_log UNION ALL
SELECT 'msg', COUNT(*) FROM sys_message UNION ALL
SELECT 'chat', COUNT(*) FROM chat_message UNION ALL
SELECT 'camera', COUNT(*) FROM camera_log UNION ALL
SELECT 'report', COUNT(*) FROM report_log;
