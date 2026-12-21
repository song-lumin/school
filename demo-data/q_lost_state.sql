SELECT id,title,item_status,founder_id,drop_point_id,lost_at,lost_recovered_at,taken_at FROM found_item WHERE item_status=8 OR lost_at IS NOT NULL ORDER BY id;
SELECT id,user_id,title,biz_type FROM sys_message WHERE biz_type IN ('LOST_REMIND') ORDER BY id DESC LIMIT 3;
SELECT id,item_id,apply_status,claimer_id,reviewed_by_admin FROM claim_apply WHERE item_id IN (20,21,203);
