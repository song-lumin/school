-- 统一复位到演示口径：20/21 未找回，203 已找回；工单 5 待确认
UPDATE dispute
SET status = 4, handler_id = NULL, handler_note = NULL, handled_at = NULL,
    credit_actual_items = NULL, credit_handler_id = NULL, credit_handled_at = NULL
WHERE id = 5;

UPDATE found_item
SET item_status = 8, lost_at = '2026-11-17 15:30:00', lost_recovered_at = NULL,
    claimed_at = NULL, takedown_reason = NULL, takedown_at = NULL, takedown_by = NULL
WHERE id = 20;

UPDATE found_item
SET item_status = 8, lost_at = '2026-11-11 16:55:46', lost_recovered_at = NULL,
    claimed_at = NULL, takedown_reason = NULL, takedown_at = NULL, takedown_by = NULL
WHERE id = 21;

UPDATE found_item
SET item_status = 8, lost_recovered_at = '2026-11-20 10:25:34'
WHERE id = 203;

SELECT id, title, item_status, lost_at, lost_recovered_at FROM found_item
WHERE lost_at IS NOT NULL ORDER BY id;
SELECT id, status, site_dispose FROM dispute WHERE id = 5;
