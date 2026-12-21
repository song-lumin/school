SELECT id, title, category, status, publisher_id, lost_location, lost_time, created_at,
       LEFT(CAST(images AS CHAR), 60) AS imgs
FROM lost_notice ORDER BY id;
SELECT COUNT(*) AS total, status, COUNT(*) c FROM lost_notice GROUP BY status;
