ALTER TABLE found_item
  ADD COLUMN is_valuable tinyint NOT NULL DEFAULT 0 AFTER perishable,
  ADD COLUMN locker_no varchar(20) NULL AFTER is_valuable;

ALTER TABLE claim_apply
  ADD COLUMN pickup_code varchar(10) NULL AFTER apply_status;

select column_name, column_type from information_schema.columns
 where table_schema='school_lost_found' and table_name='found_item' and column_name in ('is_valuable','locker_no');
select column_name, column_type from information_schema.columns
 where table_schema='school_lost_found' and table_name='claim_apply' and column_name='pickup_code';
