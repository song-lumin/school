SELECT id, LEFT(point_check_note, 70) AS note FROM dispute
WHERE point_check_note REGEXP '[a-z]{6,}' AND point_check_note NOT LIKE '%CAM%'
ORDER BY id;
