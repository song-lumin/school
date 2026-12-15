-- ③ 通知全体被终止申请人 + ④ 一件只结算一次：测试数据
INSERT INTO claim_apply (item_id, claimer_id, answer, apply_status, created_at, updated_at)
VALUES (221, 5, '白色', 2, NOW(), NOW());
UPDATE claim_apply SET reject_reason = '物品丢失，本次认领终止（工单#999）：测试数据' WHERE item_id = 221 AND claimer_id = 5;
INSERT INTO claim_apply (item_id, claimer_id, answer, apply_status, created_at, updated_at)
VALUES (221, 6, '白色', 2, NOW(), NOW());
UPDATE claim_apply SET reject_reason = '物品丢失，本次认领终止（工单#999）：测试数据' WHERE item_id = 221 AND claimer_id = 6;

INSERT INTO found_item (title, category, description, found_location, found_time, images, claim_question, reference_answer,
                        item_status, founder_id, drop_point_id, published_at, lost_at, lost_recovered_at, created_at, updated_at)
VALUES ('[TEST] 跑过空又找回的水杯', '其他', '自动化测试临时数据', '体育馆', '2026-11-20 10:00:00', '[]', '颜色？', '白色',
        8, 4, 6, '2026-11-20 11:00:00', '2026-12-01 10:00:00', '2026-12-08 10:00:00', NOW(), NOW());
SET @c = LAST_INSERT_ID();

INSERT INTO claim_apply (item_id, claimer_id, answer, apply_status, created_at, updated_at)
VALUES (@c, 5, '白色', 2, NOW(), NOW());
SET @ap = LAST_INSERT_ID();
UPDATE claim_apply SET reject_reason = '物品丢失，本次认领终止（工单#998）：测试数据' WHERE id = @ap;

INSERT INTO credit_log (user_id, change_amount, operation_type, related_item_id, related_apply_id, reason, operator_id, created_at)
VALUES (5, 1, 'LOST_VISIT', @c, @ap, '到站找不到实物，非本人责任，跑空补偿 +1（测试）', 1, NOW());

SELECT @c AS test_item_id;
