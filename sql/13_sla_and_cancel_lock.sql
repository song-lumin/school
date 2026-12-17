-- 13: 审核时限（SLA）与取消认领计数
-- 对应需求：
--   1) 认领申请长期无人审核 → 定时催办点位/管理员
--   2) 举报长期无人处置   → 定时催办管理员
--   3) 认领人现场取消满 2 次 → 锁该物品 24 小时

ALTER TABLE claim_apply
  ADD COLUMN review_remind_count INT NOT NULL DEFAULT 0 COMMENT '审核 SLA 催办次数（最多 3 次）',
  ADD COLUMN review_reminded_at DATETIME NULL COMMENT '最近一次审核催办时间',
  ADD COLUMN cancel_count INT NOT NULL DEFAULT 0 COMMENT '现场取消认领次数',
  ADD COLUMN cancel_locked_until DATETIME NULL COMMENT '取消满 2 次后的锁定截止时间';

ALTER TABLE report_log
  ADD COLUMN sla_remind_count INT NOT NULL DEFAULT 0 COMMENT '举报处置 SLA 催办次数（最多 3 次）',
  ADD COLUMN sla_reminded_at DATETIME NULL COMMENT '最近一次举报催办时间';