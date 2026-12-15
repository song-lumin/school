ALTER TABLE found_item
  ADD COLUMN lost_at DATETIME NULL COMMENT '被判为丢失待查的时间（进丢失管理的时间）',
  ADD COLUMN lost_recovered_at DATETIME NULL COMMENT '找回时间；非空即「已找回」';

UPDATE found_item fi
JOIN (SELECT item_id, MAX(created_at) AS ct FROM dispute WHERE item_id IS NOT NULL GROUP BY item_id) d
  ON d.item_id = fi.id
SET fi.lost_at = d.ct
WHERE fi.item_status = 8 AND fi.lost_at IS NULL;

UPDATE found_item SET lost_at = '2026-11-16 10:00:00'
WHERE item_status = 8 AND lost_at IS NULL;

SELECT 'after' AS tag, id, title, item_status, lost_at, lost_recovered_at FROM found_item WHERE lost_at IS NOT NULL;
