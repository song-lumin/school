SELECT id, title, LEFT(description, 60) AS d, lost_location, LEFT(CAST(images AS CHAR), 80) AS img
FROM lost_notice WHERE status = 0 ORDER BY created_at DESC;
