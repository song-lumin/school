-- 丢失档案：失主联系方式简化成「失主 + 联系电话」两栏
-- 说明：原来靠 contact_channel（站内信/线下/不联系）表达怎么找人，现场录入太绕；
--      改成当场登记失主姓名与电话，渠道由系统自动推导：
--      有平台账号 → PLATFORM（可推站内信）；没账号但有电话 → OFFLINE（电话约时间）；都没有 → NONE。
ALTER TABLE lost_record
  ADD COLUMN owner_phone VARCHAR(20) NULL COMMENT '失主联系电话（现场登记）' AFTER owner_name;