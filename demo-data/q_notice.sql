SELECT id, title, category, images, status, publisher_id, lost_location, lost_time, LEFT(description,30) AS d
FROM lost_notice ORDER BY id;
