UPDATE found_item SET item_status = 8, lost_at = '2026-11-17 15:30:00', claimed_at = NULL WHERE id = 20;
SELECT id, title, item_status, lost_at FROM found_item WHERE item_status = 8 ORDER BY id;
SELECT id, item_id, claimer_id, apply_status FROM claim_apply WHERE item_id = 20;
