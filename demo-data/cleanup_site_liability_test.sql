USE school_lost_found;

-- 只清测试用的 item20（认定→处置链路已验完），item21 的 #1 保留为演示中的「督办中」
DELETE FROM site_liability WHERE item_id = 20;
DELETE FROM sys_message WHERE biz_type = 'SITE_LIABILITY' AND related_item_id = 20;

SELECT id, item_id, point_name, status, handled_at FROM site_liability ORDER BY id;
SELECT id, user_id, title, related_item_id FROM sys_message WHERE biz_type = 'SITE_LIABILITY' ORDER BY id;
