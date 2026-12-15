-- 取走结算对象测试：末尾那条是「答错被驳回」的路人，不应拿走 +1
DELETE FROM credit_log WHERE related_item_id = 9002;
DELETE FROM sys_message WHERE related_item_id = 9002;
DELETE FROM claim_apply WHERE item_id = 9002;
DELETE FROM found_item WHERE id = 9002;
INSERT INTO found_item (id, title, category, description, found_location, found_time, drop_point_id, founder_id,
                        item_status, claim_question, reference_answer, lost_at, lost_recovered_at, created_at)
VALUES (9002, '【测试】丢后找回的钱包', '生活用品', '取走结算对象测试', '图书馆', NOW(), 1, 4,
        8, '里面有什么？', '校园卡', DATE_SUB(NOW(), INTERVAL 10 DAY), DATE_SUB(NOW(), INTERVAL 2 DAY), NOW());
-- 真正因丢失被终止的申请人：李思雨(5)
INSERT INTO claim_apply (id, item_id, claimer_id, apply_status, answer, reject_reason, created_at)
VALUES (9002, 9002, 5, 2, '校园卡', '物品丢失，本次认领终止（工单#99）：站点确认实物未能找回，本次不计你的责任', DATE_SUB(NOW(), INTERVAL 9 DAY));
-- 更晚一条：普通答错被驳回的路人 林可(13)
INSERT INTO claim_apply (id, item_id, claimer_id, apply_status, answer, reject_reason, created_at)
VALUES (9003, 9002, 13, 2, '钥匙', '答案与物品特征不一致，未通过', DATE_SUB(NOW(), INTERVAL 1 DAY));
SELECT id, apply_status, claimer_id, LEFT(reject_reason, 20) AS reason, created_at FROM claim_apply WHERE item_id = 9002 ORDER BY id;
