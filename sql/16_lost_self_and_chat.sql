-- 16：丢失档案接上「失主自己那一侧」
-- 1) 失主可以在自己的「我的丢失」里补丢失时间 / 地点 / 经过（只写自己名下档案）；
-- 2) 客服式沟通复用 chat_message 的 item_id（一物一会话），不改表结构，只补索引。
ALTER TABLE lost_record
  ADD COLUMN self_lost_at DATETIME NULL COMMENT '失主自述的丢失时间' AFTER owner_note,
  ADD COLUMN self_lost_place VARCHAR(255) NULL COMMENT '失主自述的丢失地点' AFTER self_lost_at,
  ADD COLUMN self_lost_desc VARCHAR(1000) NULL COMMENT '失主自述的丢失经过' AFTER self_lost_place,
  ADD COLUMN self_submitted_at DATETIME NULL COMMENT '失主最后一次补录时间' AFTER self_lost_desc;

CREATE INDEX idx_lost_record_owner ON lost_record (owner_user_id);
CREATE INDEX idx_chat_message_item ON chat_message (item_id);