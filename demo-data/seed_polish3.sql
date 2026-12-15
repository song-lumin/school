UPDATE claim_apply SET answer = '鼠标背面有橙色标签，接收器插在电池仓旁边' WHERE id = 110;
UPDATE claim_apply SET answer = '酒红色短款，外侧有一道浅划痕，内衬是深灰色' WHERE id = 101;
UPDATE claim_apply SET answer = '灰色针织帽，内侧有「L.K」洗标' WHERE id = 100;
SELECT id, LEFT(answer, 30) AS a FROM claim_apply WHERE id IN (100, 101, 110);
