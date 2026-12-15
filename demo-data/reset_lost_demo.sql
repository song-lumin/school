-- 测试后复位：两件物品回到 item_status=8，供现场演示两个出口按钮
UPDATE found_item SET item_status = 8, published_at = '2026-11-10 15:00:00', claimed_at = NULL,
       expire_warning_sent = 0, updated_at = '2026-11-18 09:30:00'
WHERE id = 21;

UPDATE found_item SET item_status = 8, takedown_reason = NULL, takedown_at = NULL, takedown_by = NULL,
       published_at = '2026-11-13 20:00:00', updated_at = '2026-11-19 14:50:00'
WHERE id = 203;

-- 清掉刚才接口测试产生的 4 条推送
DELETE FROM sys_message
WHERE title IN ('丢失件已找回 · 重新公开待认领', '丢失件已找回 · 可重新申请',
                '丢失件已确认丢失 · 归档结束', '丢失件已确认丢失 · 本单结束')
  AND created_at >= NOW() - INTERVAL 30 MINUTE;

SELECT 'reset' AS tag, id, title, item_status, published_at, takedown_reason, updated_at
FROM found_item WHERE id IN (21, 203) ORDER BY id;
