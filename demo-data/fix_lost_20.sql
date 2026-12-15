SELECT id, status, dispute_type, site_dispose, created_at
FROM dispute WHERE id IN (5, 6);
UPDATE found_item SET lost_recovered_at = NULL WHERE id = 20;
SELECT id, title, lost_at, lost_recovered_at FROM found_item WHERE id IN (20, 21, 203);
