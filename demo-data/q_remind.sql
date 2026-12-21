SELECT id, founder_id, title, item_status FROM found_item WHERE id IN (6,8);
SELECT id,user_id,title,biz_type,related_item_id,related_apply_id,created_at FROM sys_message WHERE biz_type='CLAIM_REMIND' ORDER BY id DESC LIMIT 5;
