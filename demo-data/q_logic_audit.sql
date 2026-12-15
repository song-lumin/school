-- 1) 账实不符：分数与流水合计不一致
SELECT u.id, u.username, u.credit_score, COALESCE(SUM(c.change_amount),0) AS log_sum,
       u.credit_score - COALESCE(SUM(c.change_amount),0) AS gap
FROM user u LEFT JOIN credit_log c ON c.user_id = u.id
GROUP BY u.id, u.username, u.credit_score
HAVING gap <> 0;

-- 2) 同一物品存在多条「有效」申请（1完成/3锁定/4待取件）
SELECT item_id, COUNT(*) AS live_cnt, GROUP_CONCAT(CONCAT(id,':',apply_status)) AS detail
FROM claim_apply WHERE apply_status IN (1,3,4) GROUP BY item_id HAVING live_cnt > 1;

-- 3) 认领中(2)/已取件(3) 但没有任何有效申请
SELECT f.id, f.item_status, f.title FROM found_item f
WHERE f.item_status IN (2,3)
  AND NOT EXISTS (SELECT 1 FROM claim_apply a WHERE a.item_id=f.id AND a.apply_status IN (1,3,4));

-- 4) 待取件(4) 挂了多久：超过 7 天还在等
SELECT a.id, a.item_id, a.apply_status, a.created_at, DATEDIFF(NOW(), a.created_at) AS days_waiting
FROM claim_apply a WHERE a.apply_status = 4 AND a.created_at < DATE_SUB(NOW(), INTERVAL 7 DAY);

-- 5) 丢失件字段自相矛盾
SELECT id, item_status, lost_at, lost_recovered_at, taken_at FROM found_item
WHERE (item_status = 8 AND lost_at IS NULL)
   OR (taken_at IS NOT NULL AND lost_recovered_at IS NULL)
   OR (taken_at IS NOT NULL AND item_status <> 8 AND item_status <> 4);

-- 6) 工单还挂着，物品却已经归档/已取件
SELECT d.id AS dispute_id, d.status, d.item_id, f.item_status FROM dispute d
JOIN found_item f ON f.id = d.item_id
WHERE d.status IN (0,3,4) AND f.item_status IN (3,4);

-- 7) 站内信指向不存在的物品
SELECT COUNT(*) AS dangling_msg FROM sys_message m
WHERE m.related_item_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM found_item f WHERE f.id = m.related_item_id);
