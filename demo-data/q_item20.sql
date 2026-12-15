SELECT id,user_id,title,biz_type,created_at FROM sys_message WHERE related_item_id=20 AND created_at >= '2026-12-10 09:25:00' ORDER BY id;
SELECT id,item_status,takedown_reason,takedown_at,takedown_by,lost_recovered_at FROM found_item WHERE id=20;
