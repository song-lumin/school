-- 丢失待查(8)的认领申请不再停在「待取件」：按新规则回填为已终止（驳回 + 原因）
-- 物品本身保留 item_status=8，供站点在站清单演示「已找回/确认丢失」两个出口
UPDATE claim_apply
SET apply_status = 2,
    reject_reason = '物品丢失，本次认领终止：站点核查确认实物已被他人拿走。若物品找回并重新公开，你可以再次申请。',
    updated_at = NOW()
WHERE item_id IN (SELECT id FROM found_item WHERE item_status = 8)
  AND apply_status = 4;

SELECT 'after' AS tag, a.id AS apply_id, a.item_id, a.apply_status, a.reject_reason
FROM claim_apply a JOIN found_item f ON f.id = a.item_id WHERE f.item_status = 8 ORDER BY a.id;
