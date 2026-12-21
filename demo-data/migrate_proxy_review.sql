ALTER TABLE claim_apply
  ADD COLUMN reviewed_by_admin tinyint NOT NULL DEFAULT 0 AFTER pickup_code;

select column_name, column_type from information_schema.columns
 where table_schema='school_lost_found' and table_name='claim_apply' and column_name='reviewed_by_admin';
