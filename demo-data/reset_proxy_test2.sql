delete from sys_message
 where related_item_id = 8 and created_at >= '2026-12-09 11:38:00';

select id, credit_score from `user` where id in (6,11);
select id, item_status, claimed_at from found_item where id=8;
select id, apply_status, reviewed_by_admin, pickup_time, credit_issued, pickup_code from claim_apply where id=14;
select count(*) as msgs_left from sys_message where related_item_id=8 and created_at >= '2026-12-09 11:38:00';
select count(*) as credits_left from credit_log where related_item_id=8 and operation_type='PICKUP_ISSUE' and related_apply_id=14;
