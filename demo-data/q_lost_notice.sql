SHOW COLUMNS FROM lost_notice;
SELECT id, title, status, category, user_id, created_at, LEFT(image_url, 40) AS img
FROM lost_notice ORDER BY id;
