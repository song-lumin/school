-- 角色扮演 + 异常情景的隔离夹具（跑完即删）
DELETE FROM claim_apply WHERE item_id BETWEEN 9301 AND 9309;
DELETE FROM found_item WHERE id BETWEEN 9301 AND 9309;

-- 9301 正常公开件（发布人张明 user4）
INSERT INTO found_item (id, title, category, description, found_location, found_time, drop_point_id, founder_id,
                        item_status, claim_question, reference_answer, published_at, created_at)
VALUES (9301, '【测试】公开水杯', '生活用品', '公开件', '图书馆', NOW(), 1, 4, 1, '什么颜色？', '蓝色', NOW(), NOW());

-- 9302 已归档件 + 一条待审申请（测「物品下架后仍能审核通过吗」）
INSERT INTO found_item (id, title, category, description, found_location, found_time, drop_point_id, founder_id,
                        item_status, claim_question, reference_answer, published_at, created_at)
VALUES (9302, '【测试】已归档耳机', '电子产品', '已归档件', '图书馆', NOW(), 1, 4, 4, '什么颜色？', '白色', NOW(), NOW());
INSERT INTO claim_apply (id, item_id, claimer_id, apply_status, answer, created_at)
VALUES (9301, 9302, 5, 0, '白色', NOW());

-- 9303 已登记失主取走、但仍挂丢失清单(8)
INSERT INTO found_item (id, title, category, description, found_location, found_time, drop_point_id, founder_id,
                        item_status, claim_question, reference_answer, lost_at, taken_at, taken_by, created_at)
VALUES (9303, '【测试】已取走的伞', '生活用品', '丢失后已交付', '图书馆', NOW(), 1, 4, 8, '伞柄颜色？', '黑色',
        DATE_SUB(NOW(), INTERVAL 5 DAY), NOW(), 2, NOW());

-- 9304 认领中(2) + 待取件申请（测重复取件、重复审核）
INSERT INTO found_item (id, title, category, description, found_location, found_time, drop_point_id, founder_id,
                        item_status, claim_question, reference_answer, created_at)
VALUES (9304, '【测试】认领中的钱包', '生活用品', '待取件', '图书馆', NOW(), 1, 4, 2, '里面有什么？', '校园卡', NOW());
INSERT INTO claim_apply (id, item_id, claimer_id, apply_status, answer, pickup_code, created_at)
VALUES (9302, 9304, 5, 4, '校园卡', '123456', NOW());
INSERT INTO claim_apply (id, item_id, claimer_id, apply_status, answer, created_at)
VALUES (9303, 9304, 13, 0, '现金', NOW());

SELECT id, item_status FROM found_item WHERE id BETWEEN 9301 AND 9304;
SELECT id, item_id, claimer_id, apply_status FROM claim_apply WHERE item_id BETWEEN 9301 AND 9304;
