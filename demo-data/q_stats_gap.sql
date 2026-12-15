SELECT 'total' AS tag, COUNT(*) AS cnt FROM found_item;
SELECT 'by-status' AS tag, item_status, COUNT(*) AS cnt FROM found_item GROUP BY item_status ORDER BY item_status;
SELECT 'by-point' AS tag, IFNULL(drop_point_id, 0) AS dp, item_status, COUNT(*) AS cnt
FROM found_item GROUP BY drop_point_id, item_status ORDER BY dp, item_status;
SELECT 'null-or-other-point' AS tag, id, title, item_status, IFNULL(drop_point_id, -1) AS dp
FROM found_item WHERE drop_point_id IS NULL OR drop_point_id NOT IN (SELECT id FROM drop_point) ORDER BY id;
