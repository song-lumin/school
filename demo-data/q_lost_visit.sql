SELECT id,user_id,change_amount,operation_type,related_item_id,related_apply_id,reason FROM credit_log WHERE operation_type='LOST_VISIT' ORDER BY id DESC LIMIT 8;
