-- 置信度来源：AI（本地 Ollama 判读）/ RULE（规则算法估分）
-- 幂等：已经存在的库重复执行不报错
SET @has_col := (
  SELECT COUNT(*) FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'claim_apply' AND COLUMN_NAME = 'confidence_source'
);
SET @ddl := IF(@has_col = 0,
  'ALTER TABLE `claim_apply` ADD COLUMN `confidence_source` VARCHAR(20) DEFAULT NULL COMMENT ''AI=模型判读, RULE=规则估分'' AFTER `confidence_reason`',
  'SELECT ''confidence_source already exists'' AS note');
PREPARE stmt FROM @ddl;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

-- 老数据统一标成规则估分，避免前端把历史 NULL 当成 AI
UPDATE `claim_apply` SET `confidence_source` = 'RULE'
WHERE `confidence_source` IS NULL AND `confidence_score` IS NOT NULL;