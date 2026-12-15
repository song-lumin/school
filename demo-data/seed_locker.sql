update found_item set is_valuable = 1, locker_no = 'A-03' where id = 207;
update found_item set is_valuable = 1, locker_no = 'B-07' where id = 7;
select id, title, item_status, is_valuable, locker_no from found_item where id in (7, 207);
select id, item_id, claimer_id, apply_status from claim_apply where item_id = 207;
