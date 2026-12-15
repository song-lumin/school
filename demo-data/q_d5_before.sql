SELECT id, status, site_verdict, site_dispose, site_suggest_items, credit_actual_items,
       credit_handler_id, credit_handled_at, handler_note, site_resolved_at
FROM dispute WHERE id = 5\G
SELECT id, item_status, published_at FROM found_item WHERE id IN (SELECT item_id FROM dispute WHERE id = 5);
SELECT id, item_id, apply_status FROM claim_apply WHERE item_id IN (SELECT item_id FROM dispute WHERE id = 5);
