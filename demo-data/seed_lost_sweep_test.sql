INSERT INTO found_item (title, category, description, found_location, found_time, images, claim_question, reference_answer, item_status,
                        founder_id, drop_point_id, published_at, lost_at, created_at, updated_at)
VALUES ('[TEST] 超期未收尾的雨伞', '其他', '自动化测试临时数据', '体育馆', '2026-10-01 10:00:00', '[]', '颜色？', '黑色', 8,
        4, 6, '2026-10-01 11:00:00', '2026-10-20 10:00:00', NOW(), NOW());
SET @a = LAST_INSERT_ID();
INSERT INTO found_item (title, category, description, found_location, found_time, images, claim_question, reference_answer, item_status,
                        founder_id, drop_point_id, published_at, lost_at, created_at, updated_at)
VALUES ('[TEST] 有工单在查的水杯', '其他', '自动化测试临时数据', '体育馆', '2026-10-01 10:00:00', '[]', '颜色？', '白色', 8,
        4, 6, '2026-10-01 11:00:00', '2026-10-20 10:00:00', NOW(), NOW());
SET @b = LAST_INSERT_ID();
INSERT INTO dispute (applicant_id, item_id, dispute_type, description, evidence_images, status, created_at, updated_at)
VALUES (4, @b, 'OTHER', '测试：工单未结案', NULL, 0, NOW(), NOW());
SELECT id, title, item_status, lost_at FROM found_item WHERE title LIKE '[TEST]%';
