-- 全系统逻辑漏洞复核（复跑用）
SELECT '① 积分账实不符' AS chk;
SELECT u.id, u.real_name, u.credit_score, COALESCE(SUM(c.change_amount),0) AS log_sum,
       u.credit_score - COALESCE(SUM(c.change_amount),0) AS gap
FROM user u LEFT JOIN credit_log c ON c.user_id = u.id
GROUP BY u.id, u.real_name, u.credit_score HAVING gap <> 0;

SELECT '② 同一件物品多条「完成」申请' AS chk;
SELECT a.item_id, COUNT(*) AS done_cnt, GROUP_CONCAT(a.id) AS apply_ids, GROUP_CONCAT(a.claimer_id) AS claimers
FROM claim_apply a WHERE a.apply_status = 1 GROUP BY a.item_id HAVING done_cnt > 1;

SELECT '③ 待取件(4) 挂在非「认领中(2)」的物品上' AS chk;
SELECT a.id AS apply_id, a.item_id, i.item_status, a.claimer_id, a.created_at
FROM claim_apply a JOIN found_item i ON i.id = a.item_id
WHERE a.apply_status = 4 AND i.item_status <> 2;

SELECT '④ 待取件(4) 超 7 天未取' AS chk;
SELECT a.id AS apply_id, a.item_id, i.title, a.claimer_id, DATEDIFF(NOW(), a.created_at) AS days_waiting
FROM claim_apply a JOIN found_item i ON i.id = a.item_id
WHERE a.apply_status = 4 AND a.created_at < DATE_SUB(NOW(), INTERVAL 7 DAY) ORDER BY days_waiting DESC;

SELECT '⑤ 已取件(3) 却没有「完成」申请' AS chk;
SELECT i.id, i.title, i.claimed_at FROM found_item i
WHERE i.item_status = 3 AND NOT EXISTS (SELECT 1 FROM claim_apply a WHERE a.item_id = i.id AND a.apply_status = 1);

SELECT '⑥ 未结工单挂在已取件/已归档物品上' AS chk;
SELECT d.id AS dispute_id, d.item_id, d.status AS dispute_status, i.item_status
FROM dispute d JOIN found_item i ON i.id = d.item_id
WHERE d.status IN (0, 3) AND i.item_status IN (3, 4);

SELECT '⑦ 丢失件字段互相矛盾' AS chk;
SELECT id, item_status, lost_at, lost_recovered_at, taken_at, auto_archived_at FROM found_item
WHERE (item_status = 8 AND lost_at IS NULL) OR (lost_recovered_at IS NOT NULL AND lost_at IS NULL)
   OR (taken_at IS NOT NULL AND lost_recovered_at IS NULL);

SELECT '⑧ 一次结算被重复发放（同人同件同类型多条）' AS chk;
SELECT user_id, related_item_id, operation_type, COUNT(*) c, SUM(change_amount) AS total
FROM credit_log WHERE operation_type IN ('CHECK_ISSUE','PICKUP_ISSUE','FORWARD_REWARD','LOST_VISIT')
GROUP BY user_id, related_item_id, operation_type HAVING c > 1;

SELECT '⑨ 站内信指向不存在物品' AS chk;
SELECT m.id, m.related_item_id FROM sys_message m
WHERE m.related_item_id IS NOT NULL
  AND NOT EXISTS (SELECT 1 FROM found_item i WHERE i.id = m.related_item_id);

SELECT '⑩ 督办单状态与物品状态' AS chk;
SELECT l.id, l.item_id, l.status AS liability_status, i.item_status, i.taken_at
FROM site_liability l JOIN found_item i ON i.id = l.item_id;
