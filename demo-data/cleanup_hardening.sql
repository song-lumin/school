DELETE FROM sys_message WHERE related_item_id IN (SELECT id FROM found_item WHERE title = '【测试】加固件');
DELETE FROM hand_in_log WHERE item_id IN (SELECT id FROM found_item WHERE title = '【测试】加固件');
DELETE FROM found_item WHERE title = '【测试】加固件';
SELECT COUNT(*) AS items_total FROM found_item;
SELECT COUNT(*) AS test_items_left FROM found_item WHERE title LIKE '【测试】%';
