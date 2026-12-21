-- 站点保管责任：丢失件被认定「站点保管不当」后生成的线下赔偿/督办记录（不进学生诚信分）
USE school_lost_found;

CREATE TABLE IF NOT EXISTS site_liability (
  id BIGINT NOT NULL AUTO_INCREMENT COMMENT '主键',
  item_id BIGINT NOT NULL COMMENT '物品ID',
  dispute_id BIGINT DEFAULT NULL COMMENT '来源工单',
  point_id BIGINT DEFAULT NULL COMMENT '站点ID',
  point_name VARCHAR(100) DEFAULT NULL COMMENT '站点名称快照',
  point_admin_id BIGINT DEFAULT NULL COMMENT '站点负责人',
  fault_type VARCHAR(30) NOT NULL DEFAULT 'CUSTODY' COMMENT '责任类型：CUSTODY 保管不当',
  description VARCHAR(500) DEFAULT NULL COMMENT '认定说明',
  status TINYINT NOT NULL DEFAULT 0 COMMENT '0 待处置 1 已处置',
  handle_note VARCHAR(500) DEFAULT NULL COMMENT '处置说明',
  handled_by BIGINT DEFAULT NULL COMMENT '处置人',
  handled_at DATETIME DEFAULT NULL COMMENT '处置时间',
  created_by BIGINT DEFAULT NULL COMMENT '认定人',
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_item (item_id),
  KEY idx_point (point_id),
  KEY idx_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='站点保管责任/督办记录（线下赔偿，不进学生诚信分）';

SELECT COUNT(*) AS site_liability_rows FROM site_liability;
