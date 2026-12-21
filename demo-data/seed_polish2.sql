UPDATE dispute SET description = '去图书馆取件时，工作人员在货架上没找到这顶针织帽，请帮忙核查是不是放错了货架。' WHERE id = 102;
UPDATE dispute SET description = '取件后发现不是我的钱包：我丢的那只外侧有一道划痕，拿到的这只外侧完好，扣子和内衬也不一样。' WHERE id = 103;
SELECT id, description FROM dispute WHERE id IN (102, 103);
