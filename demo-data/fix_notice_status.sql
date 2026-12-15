-- 统一状态口径：去掉「已找到 / 已关闭」，一律归入「已下架」，发布者仍可见并可修改重提
UPDATE lost_notice
SET status = 3,
    takedown_reason = IF(takedown_reason IS NULL,
                         CASE WHEN status = 1 THEN '发布者已自行找到（旧状态已归档）'
                              ELSE '发布者已自行删除（旧状态已归档）' END,
                         takedown_reason),
    takedown_at = IF(takedown_at IS NULL, updated_at, takedown_at),
    takedown_by = IF(takedown_by IS NULL, publisher_id, takedown_by)
WHERE status IN (1, 2);

SELECT id, title, status, takedown_reason FROM lost_notice ORDER BY id;
