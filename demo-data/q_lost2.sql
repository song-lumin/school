SELECT id, dispute_type, status, site_verdict, site_dispose, need_review, site_resolved_at,
       LEFT(COALESCE(point_check_note,''),30) AS chk
FROM dispute WHERE id IN (203, 215, 102, 906);
SELECT id, title, item_status FROM found_item WHERE id IN (203, 215, 102);
SELECT id, item_id, apply_status FROM claim_apply WHERE item_id IN (203, 215, 102);
