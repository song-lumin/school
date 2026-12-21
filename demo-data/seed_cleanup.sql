-- 1) 清理演讲会露馅的乱码 / 测试文案
UPDATE found_item SET
  title = '灰色针织帽（示例）',
  category = '其他',
  description = '灰色针织帽，内侧有「L.K」洗标，落在图书馆三楼自习区靠窗座位，已交到图书馆失物招领处。',
  found_location = '图书馆三楼自习区 靠窗座位'
WHERE id = 100;

UPDATE dispute SET
  handler_note = '现场核对：货架编号与登记位置不一致，实物已由站点归位并拍照留存，认领人可凭签字合影重新取件。',
  point_check_note = '已核对货架 A 区与登记表，实物在 B 区第三层，已归位并拍照存档。'
WHERE id = 102;

UPDATE dispute SET
  handler_note = '不符成立：取到的包装盒内只有泡沫内衬与说明书，实物已由站点收回并重新走公开流程。'
WHERE id = 103;

UPDATE dispute SET
  point_check_note = '核对取件照片与货架记录：该件确系他人招领，取件人未核对特征即领走；已通知站点收回。'
WHERE id = 904;

DELETE FROM chat_message WHERE dispute_id = 108;

UPDATE sys_message SET content = REPLACE(content, '去阿斯顿飞过', '灰色针织帽（示例）')
WHERE content LIKE '%去阿斯顿飞过%';

UPDATE sys_message SET content = REPLACE(content, '司法活动司法活动开始疯狂老鼠大家按付款',
  '实物仍在站，货架位置与登记不一致，站点已归位并拍照留存，可凭签字合影重新领取。')
WHERE content LIKE '%司法活动%';

UPDATE sys_message SET content = REPLACE(content, '温热微软岁的法国海军航空旅客篇【吃顿饭v如果不听话你已经慕课，il。偶',
  '货架 A 区与登记表不一致，实物在 B 区第三层，已归位。')
WHERE content LIKE '%温热微软%';
