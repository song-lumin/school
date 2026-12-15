DELETE FROM dispute WHERE id = 9101;
DELETE FROM claim_apply WHERE item_id = 9101;
DELETE FROM found_item WHERE id = 9101;
INSERT INTO found_item (id, title, category, description, found_location, found_time, drop_point_id, founder_id,
                        item_status, claim_question, reference_answer, claimed_at, created_at)
VALUES (9101, '【测试】已取件的耳机', '电子产品', '已取件后判丢失守卫测试', '图书馆', NOW(), 1, 4,
        3, '什么颜色？', '白色', NOW(), NOW());
INSERT INTO claim_apply (id, item_id, claimer_id, apply_status, answer, pickup_time, created_at)
VALUES (9101, 9101, 5, 1, '白色', NOW(), NOW());
INSERT INTO dispute (id, applicant_id, apply_id, item_id, dispute_type, description, status, created_at)
VALUES (9101, 5, 9101, 9101, 'ITEM_NOT_FOUND', '测试：已取件后又点找不到实物', 0, NOW());
SELECT d.id, d.dispute_type, d.status, i.item_status FROM dispute d JOIN found_item i ON i.id = d.item_id WHERE d.id = 9101;
