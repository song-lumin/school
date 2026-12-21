-- 待取件超期释放的隔离测试夹具（跑完即删）
DELETE FROM claim_apply WHERE id = 9001;
DELETE FROM found_item WHERE id = 9001;
INSERT INTO found_item (id, title, category, description, found_location, found_time, drop_point_id,
                        founder_id, item_status, claim_question, reference_answer, published_at, created_at)
VALUES (9001, '【测试】超期未取水杯', '生活用品', '超期释放测试件', '图书馆', NOW(), 1,
        4, 2, '什么颜色？', '蓝色', NOW(), NOW());
INSERT INTO claim_apply (id, item_id, claimer_id, apply_status, answer, created_at, pickup_code)
VALUES (9001, 9001, 5, 4, '蓝色', DATE_SUB(NOW(), INTERVAL 40 DAY), '000001');
SELECT id, item_status FROM found_item WHERE id = 9001;
SELECT id, item_id, apply_status, created_at FROM claim_apply WHERE id = 9001;
