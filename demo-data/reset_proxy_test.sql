-- 代审测试复位：撤销 +3、还原申请与物品、清掉本轮通知
delete from credit_log where related_item_id = 8 and id = 760;
update `user` set credit_score = credit_score - 3 where id = 11;

update claim_apply
   set apply_status = 0, reviewed_by_admin = 0, pickup_time = null,
       pickup_photo = null, pickup_signature = null, credit_issued = 0, pickup_code = null
 where id = 14;

update found_item set item_status = 1, claimed_at = null where id = 8;

delete from sys_message
 where item_id = 8 and created_at >= '2026-12-09 11:38:00';

select id, credit_score from `user` where id in (6,11);
select id, item_status, claimed_at from found_item where id=8;
select id, apply_status, reviewed_by_admin, pickup_time, credit_issued from claim_apply where id=14;
select count(*) as msgs from sys_message where item_id=8 and created_at >= '2026-12-09 11:38:00';
