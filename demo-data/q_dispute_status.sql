SELECT 'by-status' AS tag, status, COUNT(*) AS cnt FROM dispute GROUP BY status ORDER BY status;
SELECT 'row3' AS tag, id, dispute_type, item_id, status, point_checker_id, LEFT(IFNULL(point_check_note,''),44) AS note, handler_note
FROM dispute WHERE status = 3 ORDER BY id;
