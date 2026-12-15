USE school_lost_found;

SELECT id, title, founder_id, actual_founder_id, drop_point_id, item_status,
       is_valuable, locker_no, claimed_at
FROM found_item WHERE id = 6;

SELECT id, item_id, claimer_id, apply_status, reviewed_by_admin, pickup_code
FROM claim_apply WHERE item_id = 6 ORDER BY id;

SELECT id, name, admin_id FROM drop_point ORDER BY id;
