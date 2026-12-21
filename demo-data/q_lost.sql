DESCRIBE dispute;
SELECT id, dispute_type, status, site_verdict, item_dispose, need_review, site_check_note
FROM dispute WHERE id IN (203, 215, 102, 906);
SELECT id, title, item_status, claim_id FROM found_item WHERE id IN (203, 215, 102);
SELECT id, item_id, apply_status FROM claim_apply WHERE item_id IN (203, 215);
