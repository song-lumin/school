SELECT id, title, founder_id, actual_founder_id, item_status, created_at
FROM found_item WHERE title LIKE '【测试】%' ORDER BY id;
