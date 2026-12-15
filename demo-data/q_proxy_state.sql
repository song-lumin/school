select table_name from information_schema.tables where table_schema='school_lost_found' and table_name like '%user%';
select id, credit_score from `user` where id in (6,11);
select id, item_id, apply_status, reviewed_by_admin, pickup_time, credit_issued from claim_apply where item_id=8;
select count(*) locked_cnt from claim_apply where item_id=8 and apply_status=3;
