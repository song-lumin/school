SELECT id, title, item_status, lost_at, lost_recovered_at, takedown_reason FROM found_item WHERE id IN (20, 21, 203);
SELECT id, item_id, apply_status, LEFT(IFNULL(reject_reason,''), 28) AS why FROM claim_apply WHERE item_id IN (20, 21, 203);
