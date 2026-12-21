SELECT id, user_id, change_amount, operation_type, related_item_id, related_apply_id, reason, created_at
FROM credit_log WHERE (user_id = 13 AND related_item_id = 9) OR (user_id = 7 AND related_item_id = 14) ORDER BY id;
SELECT id, item_id, claimer_id, apply_status, reject_reason, pickup_time FROM claim_apply WHERE item_id IN (9, 14) ORDER BY item_id, id;
