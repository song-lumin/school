SELECT TABLE_NAME, COLUMN_NAME, DATA_TYPE, CHARACTER_MAXIMUM_LENGTH
FROM information_schema.COLUMNS
WHERE TABLE_SCHEMA='school_lost_found'
  AND ((TABLE_NAME='claim_apply' AND COLUMN_NAME IN ('answer','reject_reason','pickup_photo','pickup_signature'))
    OR (TABLE_NAME='found_item' AND COLUMN_NAME IN ('title','description','found_location','claim_question','reference_answer','takedown_reason'))
    OR (TABLE_NAME='user' AND COLUMN_NAME IN ('real_name','username','phone')))
ORDER BY TABLE_NAME, COLUMN_NAME;
