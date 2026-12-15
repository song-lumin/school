DESCRIBE claim_apply;
SELECT id, item_id, claimer_id, apply_status, reject_count, LEFT(COALESCE(close_reason,''),24) AS cr
FROM claim_apply WHERE item_id = 203;
