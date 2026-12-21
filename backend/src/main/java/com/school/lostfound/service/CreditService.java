package com.school.lostfound.service;

public interface CreditService {
    void issueCredit(Long userId, int amount, String operationType,
                     Long relatedItemId, Long relatedApplyId, String reason, Long operatorId);

    void rollbackCredits(Long itemId, Long applyId, Long claimerId, String reason, Long operatorId);

    /**
     * 幂等发放：同一用户、同一操作类型、同一物品只发一次。
     * 用于物品因误领/冒领被退回并重新公开后，避免同一件物品重复发放奖励。
     */
    void issueCreditOnce(Long userId, int amount, String operationType,
                         Long relatedItemId, Long relatedApplyId, String reason, Long operatorId);

    /**
     * 该用户在这件物品上是否还有一笔「未回滚」的拾获 +3。
     * 用于按「成交」结算：首次发、上次成交被判无效已回滚后，真失主再次取件时补发一次。
     */
    boolean hasLivePickupReward(Long userId, Long itemId);

    /**
     * 该用户在这件物品上是否已经拿过某一类型的分（如跑空补偿 LOST_VISIT）。
     * 用于「一个申请只结算一次」：跑空补偿发过，找回后再取件就不再发认领 +1。
     */
    boolean hasCredit(Long userId, Long itemId, String operationType);
}
