SELECT id, item_id, claimer_id, apply_status, pickup_time, LEFT(reject_reason, 30) AS reason FROM claim_apply WHERE item_id = 13;
