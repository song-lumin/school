SELECT 'lost-items' AS tag, id, title, item_status, drop_point_id, found_location FROM found_item WHERE item_status = 8 ORDER BY id;
SELECT 'lost-applies' AS tag, a.id AS apply_id, a.item_id, a.apply_status, a.claimant_id, a.reject_reason
FROM claim_apply a JOIN found_item f ON f.id = a.item_id WHERE f.item_status = 8 ORDER BY a.id;
SELECT 'apply-status-count' AS tag, apply_status, COUNT(*) AS cnt FROM claim_apply WHERE item_id IN (SELECT id FROM found_item WHERE item_status = 8) GROUP BY apply_status;
