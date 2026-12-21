-- 14: 待归还兜底（14 天催办 / 30 天作废）+ 误领阈值所需的定位字段
-- 说明：待归还此前只能由点位手动点「归还入库」，误领人不送回就永久卡住；
--       这里补上起点时间与催办标记，交给 ReturningSweepTask 每天巡检。

ALTER TABLE found_item
    ADD COLUMN returning_at DATETIME NULL COMMENT 'transfer into RETURNING' AFTER lost_remind_at,
    ADD COLUMN returning_remind_at DATETIME NULL COMMENT '14-day remind sent at' AFTER returning_at;