UPDATE found_item SET found_time_text = '闭馆前半小时' WHERE id = 200;
UPDATE found_item SET found_time_text = '中午取快递时' WHERE id = 201;
UPDATE found_item SET found_time_text = '下午自习时段' WHERE id = 202;
UPDATE found_item SET found_time_text = '晚间训练结束后' WHERE id = 203;
UPDATE found_item SET found_time_text = '上午课间' WHERE id = 204;
UPDATE found_item SET found_time_text = '早课前' WHERE id = 205;
UPDATE found_item SET found_time_text = '早上出门时' WHERE id = 206;
UPDATE found_item SET found_time_text = '上午借还书时' WHERE id = 207;
UPDATE found_item SET found_time_text = '下午比赛期间' WHERE id = 208;
UPDATE found_item SET found_time_text = '上午自习期间' WHERE id = 209;
UPDATE found_item SET found_time_text = '中午' WHERE id = 210;
UPDATE found_item SET found_time_text = '下午下课后' WHERE id = 211;
UPDATE found_item SET found_time_text = '上午' WHERE id = 212;
UPDATE found_item SET found_time_text = '下午' WHERE id = 213;
UPDATE found_item SET found_time_text = '早上打水时' WHERE id = 214;
UPDATE found_item SET found_time_text = '傍晚散场后' WHERE id = 215;

UPDATE sys_message SET is_read = 1 WHERE is_read = 0 AND id < 300;
SELECT 'unread by user' AS k, user_id, COUNT(*) AS n FROM sys_message WHERE is_read = 0 GROUP BY user_id ORDER BY user_id;
