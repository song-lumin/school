-- 丢失件收尾闭环：取走登记 / 3 天催办 / 30 天自动归档
SET @db = 'school_lost_found';

SELECT IF(COUNT(*) = 0,
    'ALTER TABLE found_item ADD COLUMN taken_at DATETIME NULL COMMENT ''失主已取走时间'' AFTER lost_recovered_at',
    'DO 0') INTO @s
FROM information_schema.COLUMNS
WHERE TABLE_SCHEMA = @db AND TABLE_NAME = 'found_item' AND COLUMN_NAME = 'taken_at';
PREPARE st FROM @s; EXECUTE st; DEALLOCATE PREPARE st;

SELECT IF(COUNT(*) = 0,
    'ALTER TABLE found_item ADD COLUMN taken_by BIGINT NULL COMMENT ''取走登记经办人'' AFTER taken_at',
    'DO 0') INTO @s
FROM information_schema.COLUMNS
WHERE TABLE_SCHEMA = @db AND TABLE_NAME = 'found_item' AND COLUMN_NAME = 'taken_by';
PREPARE st FROM @s; EXECUTE st; DEALLOCATE PREPARE st;

SELECT IF(COUNT(*) = 0,
    'ALTER TABLE found_item ADD COLUMN lost_remind_at DATETIME NULL COMMENT ''判丢满3天催办时间'' AFTER taken_by',
    'DO 0') INTO @s
FROM information_schema.COLUMNS
WHERE TABLE_SCHEMA = @db AND TABLE_NAME = 'found_item' AND COLUMN_NAME = 'lost_remind_at';
PREPARE st FROM @s; EXECUTE st; DEALLOCATE PREPARE st;

SELECT IF(COUNT(*) = 0,
    'ALTER TABLE found_item ADD COLUMN auto_archived_at DATETIME NULL COMMENT ''系统自动归档时间'' AFTER lost_remind_at',
    'DO 0') INTO @s
FROM information_schema.COLUMNS
WHERE TABLE_SCHEMA = @db AND TABLE_NAME = 'found_item' AND COLUMN_NAME = 'auto_archived_at';
PREPARE st FROM @s; EXECUTE st; DEALLOCATE PREPARE st;

DESC found_item;
