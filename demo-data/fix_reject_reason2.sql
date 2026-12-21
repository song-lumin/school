UPDATE claim_apply
SET reject_reason = '物品丢失，本次认领终止：站点核查确认实物已被他人拿走。物品找回后站点会直接通知你到站领取，不再重开线上认领。'
WHERE reject_reason LIKE '%若物品找回并重新公开%';
SELECT id, item_id, reject_reason FROM claim_apply WHERE reject_reason LIKE '%物品丢失%';
