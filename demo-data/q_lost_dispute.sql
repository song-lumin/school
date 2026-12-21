SELECT i.id AS item_id, i.title, i.item_status, i.drop_point_id, i.lost_recovered_at,
       d.id AS dispute_id, d.status AS dispute_status, d.dispute_type
FROM found_item i
LEFT JOIN dispute d ON d.item_id = i.id
WHERE i.item_status = 8
ORDER BY i.id;
