UPDATE claim_apply
SET reject_reason = '物品丢失，本次认领终止：站点核查确认实物已被他人拿走。若物品找回并重新公开，你可以再次申请。'
WHERE item_id IN (SELECT id FROM found_item WHERE item_status = 8)
  AND apply_status = 2
  AND reject_reason LIKE '物品丢失%';
