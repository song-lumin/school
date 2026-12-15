-- 找回后物品保持「丢失待查」，只把丢失管理标为已找回
UPDATE found_item
SET item_status = 8, lost_recovered_at = '2026-11-20 10:25:34', claimed_at = NULL
WHERE id = 203;

SELECT id, title, item_status, lost_at, lost_recovered_at FROM found_item
WHERE lost_at IS NOT NULL ORDER BY id;
