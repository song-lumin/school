SELECT id, contact_info FROM lost_notice WHERE id IN (1, 100);
UPDATE lost_notice
SET title = '寻找白色星星保温杯',
    description = '乳白色杯身印满小星星，按压式杯盖带锁扣，杯底贴了一张写着我名字的标签。上午在图书馆三楼自习区接了热水，走的时候落在窗边长桌上。',
    lost_location = '图书馆三楼自习区',
    lost_time = '2026-11-20 09:40:00',
    updated_at = '2026-11-20 10:35:00'
WHERE id = 100;
SELECT id, title, lost_location, status FROM lost_notice WHERE id = 100;
