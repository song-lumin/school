SELECT '=== lost_notice rows ===' AS x;
SELECT id, title, status, publisher_id, DATE(created_at) AS c FROM lost_notice ORDER BY id;
SELECT '=== hand_in_log columns ===' AS x;
SELECT column_name, column_type FROM information_schema.columns WHERE table_schema='school_lost_found' AND table_name='hand_in_log' ORDER BY ordinal_position;
SELECT '=== report types ===' AS x;
SELECT DISTINCT report_type, status FROM report_log;
SELECT '=== user columns ===' AS x;
SELECT column_name, column_type FROM information_schema.columns WHERE table_schema='school_lost_found' AND table_name='user' ORDER BY ordinal_position;
