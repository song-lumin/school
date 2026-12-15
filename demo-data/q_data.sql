SELECT '=== counts ===' AS x;
SELECT 'dispute', COUNT(*) FROM dispute
UNION ALL SELECT 'apply', COUNT(*) FROM claim_apply
UNION ALL SELECT 'item', COUNT(*) FROM found_item
UNION ALL SELECT 'credit', COUNT(*) FROM credit_log
UNION ALL SELECT 'msg', COUNT(*) FROM sys_message
UNION ALL SELECT 'report', COUNT(*) FROM report_log
UNION ALL SELECT 'camera', COUNT(*) FROM camera_log
UNION ALL SELECT 'chat', COUNT(*) FROM chat_message
UNION ALL SELECT 'notice', COUNT(*) FROM lost_notice;

SELECT '=== dispute rows ===' AS x;
SELECT id, applicant_id, apply_id, item_id, dispute_type, status, site_verdict, site_dispose, site_suggest_items, need_review, site_unresponsive, handler_id, LEFT(description,18) AS d FROM dispute ORDER BY id;

SELECT '=== item status map ===' AS x;
SELECT id, item_status, category, perishable, drop_point_id, LEFT(title,14) AS t, DATE(published_at) AS pub, DATE(claimed_at) AS clm FROM found_item ORDER BY id;

SELECT '=== apply rows ===' AS x;
SELECT id, item_id, claimer_id, apply_status, credit_issued, credit_rollback, DATE(created_at) AS c FROM claim_apply ORDER BY id;

SELECT '=== credit type dist ===' AS x;
SELECT operation_type, COUNT(*) FROM credit_log GROUP BY operation_type;

SELECT '=== users ===' AS x;
SELECT id, username, role, credit_score, misclaim_count, status FROM user ORDER BY id;
