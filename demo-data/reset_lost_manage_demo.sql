UPDATE dispute
SET status = 4, handler_id = NULL, handler_note = NULL, handled_at = NULL,
    credit_actual_items = NULL, credit_handler_id = NULL, credit_handled_at = NULL
WHERE id = 5;

UPDATE found_item
SET item_status = 8, lost_at = '2026-11-17 15:30:00', lost_recovered_at = NULL, claimed_at = NULL
WHERE id = 20;

SELECT id, status, site_dispose, handled_at FROM dispute WHERE id = 5;
SELECT id, title, item_status, lost_at, lost_recovered_at FROM found_item WHERE id IN (20, 21, 203) ORDER BY id;
