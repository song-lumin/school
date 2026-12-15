SELECT id,user_id,change_amount,operation_type,related_item_id,related_apply_id,reason,created_at
FROM credit_log WHERE related_item_id IN (20,21,203) ORDER BY id DESC LIMIT 14;
SELECT id,user_id,title,biz_type,related_item_id FROM sys_message
WHERE biz_type='LOST_REMIND' OR (biz_type='RETURN' AND related_item_id IN (20,203,220,221)) ORDER BY id DESC LIMIT 12;
