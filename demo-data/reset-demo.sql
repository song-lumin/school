-- ============================================================
-- 拾回 · 答辩演示复位脚本（只复位 #22 这一条演示链）
-- 用法：
--   docker exec -i school-mysql mysql -uroot -proot123456 -D school_lost_found \
--     --default-character-set=utf8mb4 < reset-demo.sql
-- 作用：把 #22 深蓝色保温杯打回「已送到 · 待入库」，清掉这一件的
--       认领单、图片指纹、积分流水，积分按演示初始值重设。
-- 注意：不动 #217/#101/#200（待归还支线）、#21（丢失档案支线）。
-- ============================================================

-- 1) #22 退回「已送到 · 待入库」，题目与贵重标记清空
UPDATE found_item
   SET item_status = 6,
       claim_question = '',
       reference_answer = NULL,
       is_valuable = 0,
       locker_no = NULL,
       perishable = 0
 WHERE id = 22;

-- 故意停在「已送到 4 天」：答辩时点位「待入站」里这一行就是红标（超 3 天未核对）
UPDATE hand_in_log
   SET hand_in_status = 1,
       handed_in_at   = DATE_SUB(NOW(), INTERVAL 4 DAY),
       checked_at     = NULL,
       checked_by     = NULL,
       credit_issued  = 0,
       credit_issued_at = NULL
 WHERE item_id = 22;

-- 2) 清掉这一件产生的认领单、图片指纹、积分流水
--    （credit_log 的关联字段是 related_item_id，不是 item_id）
DELETE FROM claim_apply WHERE item_id = 22;
DELETE FROM item_image_fingerprint WHERE item_id = 22;
DELETE FROM credit_log WHERE related_item_id = 22;

-- 3) 积分按演示初始值重设
UPDATE user SET credit_score = 29 WHERE username = 'user1';
UPDATE user SET credit_score = 20 WHERE username = 'user2';
UPDATE user SET credit_score = 16 WHERE username = 'user3';
UPDATE user SET credit_score =  8 WHERE username = 'user4';
UPDATE user SET credit_score = 30 WHERE username = 'user5';
UPDATE user SET credit_score = 14 WHERE username = 'user6';
UPDATE user SET credit_score =  2 WHERE username = 'user7';
UPDATE user SET credit_score = 17 WHERE username = 'user8';
UPDATE user SET credit_score = 32 WHERE username = 'user9';
UPDATE user SET credit_score = 15 WHERE username = 'user10';
UPDATE user SET credit_score =  1 WHERE username = 'user11';

-- 4) 自查：三行输出都应该是「6 / 1 / 0」
SELECT (SELECT item_status FROM found_item WHERE id = 22) AS item_status,
       (SELECT hand_in_status FROM hand_in_log WHERE item_id = 22) AS hand_in_status,
       (SELECT COUNT(*) FROM claim_apply WHERE item_id = 22) AS 认领单数;