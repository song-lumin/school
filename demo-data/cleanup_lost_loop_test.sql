-- 清理本轮 e2e 测试数据，并把 item20 / item203 还原为「已找回未取走」演示态
DELETE FROM credit_log WHERE related_item_id IN (220, 221, 222);
DELETE FROM sys_message WHERE related_item_id IN (220, 221, 222);
DELETE FROM claim_apply WHERE item_id IN (220, 221, 222);
DELETE FROM dispute WHERE item_id IN (220, 221, 222);
DELETE FROM found_item WHERE id IN (220, 221, 222);

-- 取走结算的测试积分与通知一并撤回，人物分数同步减回
DELETE FROM credit_log WHERE id IN (761, 762, 763, 764);
DELETE FROM sys_message WHERE id IN (768, 769, 772, 773);
UPDATE user SET credit_score = credit_score - 4 WHERE id = 5;
UPDATE user SET credit_score = credit_score - 3 WHERE id = 9;
UPDATE user SET credit_score = credit_score - 1 WHERE id = 13;

UPDATE found_item SET taken_at = NULL, taken_by = NULL WHERE id IN (20, 203);

SELECT id, title, item_status, lost_at, lost_recovered_at, taken_at, lost_remind_at, auto_archived_at
FROM found_item WHERE lost_at IS NOT NULL ORDER BY id;
SELECT id, credit_score FROM user WHERE id IN (4, 5, 9, 13);
