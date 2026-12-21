SELECT id, status, handler_id, handler_note, handled_at, site_verdict, site_dispose, need_review,
       credit_actual_items, credit_handler_id, credit_handled_at
FROM dispute WHERE id = 5\G
SELECT COUNT(*) AS cnt FROM message WHERE biz_type = 'DISPUTE' AND content LIKE '%积分已处置%';
SELECT id, user_id, biz_type, title, created_at FROM message ORDER BY id DESC LIMIT 6;
SELECT id, item_status, lost_recovered_at FROM found_item WHERE id = 20;
