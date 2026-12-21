UPDATE claim_apply
SET reject_reason = REPLACE(reject_reason,
    '若物品找回，站点会重新公开，你可以再次申请。',
    '物品找回后站点会直接通知你到站领取，不再重开线上认领。')
WHERE reject_reason LIKE '%若物品找回，站点会重新公开%';
SELECT id, item_id, apply_status, reject_reason FROM claim_apply WHERE reject_reason LIKE '%物品丢失%';
