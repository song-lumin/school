SELECT id, item_id, apply_status, LEFT(reject_reason, 34) AS reason FROM claim_apply WHERE id = 204;
SELECT id, apply_status FROM claim_apply WHERE apply_status = 4;
