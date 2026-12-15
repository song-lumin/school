UPDATE lost_notice
SET status = 3,
    description = '粉色陶瓷杯，杯身有细小的磨砂颗粒感，把手处有一道很浅的磕痕。下午在教学楼 A 座饮水间接水后放在操作台上，回来就不见了。',
    takedown_reason = '发布者已自行删除（旧状态已归档）',
    takedown_at = '2026-11-03 17:20:00',
    takedown_by = 11
WHERE id = 4;
SELECT id, title, status, LEFT(description, 20) AS d FROM lost_notice WHERE id IN (4, 10);
