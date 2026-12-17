package com.school.lostfound.service.impl;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.baomidou.mybatisplus.core.metadata.IPage;
import com.baomidou.mybatisplus.extension.plugins.pagination.Page;
import com.school.lostfound.dto.ClaimApplyRequest;
import com.school.lostfound.dto.ClaimRejectRequest;
import com.school.lostfound.entity.ClaimApply;
import com.school.lostfound.entity.CreditLog;
import com.school.lostfound.entity.DropPoint;
import com.school.lostfound.entity.FoundItem;
import com.school.lostfound.entity.User;
import com.school.lostfound.enums.ClaimStatus;
import com.school.lostfound.enums.ItemStatus;
import com.school.lostfound.enums.UserRole;
import com.school.lostfound.exception.BusinessException;
import com.school.lostfound.mapper.ClaimApplyMapper;
import com.school.lostfound.mapper.CreditLogMapper;
import com.school.lostfound.mapper.DropPointMapper;
import com.school.lostfound.mapper.FoundItemMapper;
import com.school.lostfound.mapper.UserMapper;
import com.school.lostfound.service.ClaimService;
import com.school.lostfound.service.ai.ClaimConfidenceService;
import com.school.lostfound.service.CreditService;
import com.school.lostfound.service.MessageService;
import com.school.lostfound.service.RiskControlService;
import com.school.lostfound.vo.ClaimApplyVO;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.data.redis.core.RedisTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.Duration;
import java.time.LocalDateTime;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.stream.Collectors;

@Slf4j
@Service
@RequiredArgsConstructor
public class ClaimServiceImpl implements ClaimService {

    private static final int MAX_REJECT_COUNT = 3;
    private static final int LOCK_HOURS = 24;
    private static final int CHECK_ISSUE_CREDIT = 1;
    private static final int PICKUP_ISSUE_CREDIT = 3;
    private static final int CLAIMANT_CREDIT = 1;

    /** 现场取消认领满这个次数 → 该物品对该用户关闭 24 小时（防占坑） */
    private static final int CANCEL_LOCK_THRESHOLD = 2;
    /** 取消锁定时长（小时） */
    private static final int CANCEL_LOCK_HOURS = 24;
    /** 认领审核 SLA：待审超过这么多小时开始催 */
    private static final int REVIEW_SLA_HOURS = 24;
    /** 单笔申请最多催办次数 */
    private static final int REVIEW_MAX_REMIND = 3;

    /** 累计误领满这个次数 → 该用户 24 小时内不能提交任何认领（只限制，不叠加扣分） */
    private static final int MISCLAIM_LOCK_THRESHOLD = 3;
    /** 误领锁定小时数：从最近一次计次算起 */
    private static final int MISCLAIM_LOCK_HOURS = 24;

    private final ClaimApplyMapper claimApplyMapper;
    private final FoundItemMapper foundItemMapper;
    private final UserMapper userMapper;
    private final DropPointMapper dropPointMapper;
    private final CreditLogMapper creditLogMapper;
    private final CreditService creditService;
    private final RiskControlService riskControlService;
    private final MessageService messageService;
    private final ClaimConfidenceService claimConfidenceService;
    private final RedisTemplate<String, Object> redisTemplate;
    /** 物品重新公开时回捞寻物启事（独立组件，避免与 LostNoticeService 循环依赖） */
    private final RepublishNoticeMatcher republishNoticeMatcher;

    @Override
    @Transactional
    public ClaimApplyVO apply(ClaimApplyRequest request, Long currentUserId) {
        return applyInternal(request, null, currentUserId);
    }

    @Override
    @Transactional
    public ClaimApplyVO applyForward(ClaimApplyRequest request, Long sourceNoticeId, Long currentUserId) {
        return applyInternal(request, sourceNoticeId, currentUserId);
    }

    private ClaimApplyVO applyInternal(ClaimApplyRequest request, Long sourceNoticeId, Long currentUserId) {
        if (riskControlService.containsSensitiveWord(request.getAnswer())) {
            throw new BusinessException(400, "回答内容包含敏感词，请修改后重新提交");
        }

        FoundItem item = foundItemMapper.selectById(request.getItemId());
        if (item == null) {
            throw new BusinessException(404, "物品不存在");
        }
        if (!item.getItemStatus().equals(ItemStatus.PUBLIC.getCode())) {
            throw new BusinessException(409, "物品当前不可认领");
        }
        if (item.getFounderId().equals(currentUserId)) {
            throw new BusinessException(400, "不能认领自己发布的物品");
        }

        // 误领次数此前只累计、不生效：记满 5 次和 0 次一样。
        // 口径：累计误领满 3 次，从「最近一次计次」起 24 小时内不能再提交任何认领；
        // 只限制提交，不叠加扣分（扣分已在误领/冒领结案时一次性算过）。
        enforceMisclaimLock(currentUserId);

        String lockKey = "claim:lock:" + request.getItemId() + ":" + currentUserId;
        Boolean locked = redisTemplate.opsForValue()
                .setIfAbsent(lockKey, "1", Duration.ofSeconds(5));
        if (Boolean.FALSE.equals(locked)) {
            throw new BusinessException(409, "请勿重复提交");
        }

        LambdaQueryWrapper<ClaimApply> wrapper = new LambdaQueryWrapper<>();
        wrapper.eq(ClaimApply::getItemId, request.getItemId())
                .eq(ClaimApply::getClaimerId, currentUserId);
        ClaimApply existing = claimApplyMapper.selectOne(wrapper);

        // 现场取消满 2 次的冷却期：挡在提交这一端，否则「占着位置又不去取」没有任何代价
        if (existing != null && existing.getCancelLockedUntil() != null
                && existing.getCancelLockedUntil().isAfter(LocalDateTime.now())) {
            long remainHours = Duration.between(LocalDateTime.now(), existing.getCancelLockedUntil()).toHours() + 1;
            throw new BusinessException(409, "你在该物品现场取消过 "
                    + (existing.getCancelCount() == null ? 2 : existing.getCancelCount())
                    + " 次认领，需再等约 " + remainHours + " 小时才能重新申请");
        }

        if (existing != null) {
            if (existing.getApplyStatus().equals(ClaimStatus.LOCKED.getCode())) {
                // 锁定24h到期后解锁，wrong_try_count清零，方可再次提交回答
                if (existing.getUpdatedAt() == null
                        || existing.getUpdatedAt().plusHours(LOCK_HOURS).isBefore(LocalDateTime.now())) {
                    existing.setApplyStatus(ClaimStatus.REJECTED.getCode());
                    existing.setRejectCount(0);
                    claimApplyMapper.updateById(existing);
                } else {
                    throw new BusinessException(409, "认领被驳回3次，已锁定，请24小时后再试");
                }
            }
            if (existing.getApplyStatus().equals(ClaimStatus.PENDING.getCode())
                    || existing.getApplyStatus().equals(ClaimStatus.APPROVED_WAITING_PICKUP.getCode())) {
                throw new BusinessException(409, "您已提交过认领申请，请等待审核");
            }
        }

        ClaimApply apply = existing != null ? existing : new ClaimApply();

        // 查询用户信用分和历史成功认领次数，用于置信度综合计算
        User claimer = userMapper.selectById(currentUserId);
        int creditScore = claimer != null && claimer.getCreditScore() != null ? claimer.getCreditScore() : 0;
        LambdaQueryWrapper<ClaimApply> successWrapper = new LambdaQueryWrapper<>();
        successWrapper.eq(ClaimApply::getClaimerId, currentUserId)
                .eq(ClaimApply::getApplyStatus, ClaimStatus.COMPLETED.getCode());
        long successCount = claimApplyMapper.selectCount(successWrapper);
        int existingRejectCount = existing != null && existing.getRejectCount() != null ? existing.getRejectCount() : 0;

        // 置信度：AI 语义判读优先（本地 Ollama），不可用时自动降级规则算法；两者都只给建议分
        ClaimConfidenceService.Judgement confidence = claimConfidenceService.judge(
                request.getAnswer(), item.getTitle(), item.getDescription(), item.getClaimQuestion(),
                item.getReferenceAnswer(),
                creditScore, (int) successCount, existingRejectCount, List.of());
        apply.setItemId(request.getItemId());
        apply.setSourceNoticeId(sourceNoticeId);
        apply.setClaimerId(currentUserId);
        apply.setAnswer(request.getAnswer());
        apply.setConfidenceScore(confidence.score());
        apply.setLowConfidence(confidence.lowConfidence() ? 1 : 0);
        apply.setConfidenceReason(confidence.reason());
        apply.setConfidenceSource(confidence.source());
        apply.setApplyStatus(ClaimStatus.PENDING.getCode());
        apply.setCreditIssued(0);
        apply.setCreditRollback(0);
        // 重新提交后旧的驳回原因必须清掉，否则新申请还挂着上一轮的驳回理由
        apply.setRejectReason(null);

        if (existing == null) {
            apply.setRejectCount(0);
            claimApplyMapper.insert(apply);
        } else {
            claimApplyMapper.updateById(apply);
        }

        // 有新申请时通知点位负责人（审批权在点位，发布人不参与）；没有点位负责人时兜底通知发布人
        Long applyPublisherId = item.getActualFounderId() != null ? item.getActualFounderId() : item.getFounderId();
        String applyClaimerName = claimer == null ? "用户"
                : (claimer.getRealName() != null && !claimer.getRealName().isBlank()
                ? claimer.getRealName() : claimer.getUsername());
        String confidenceHint = confidence.lowConfidence()
                ? "该回答置信度偏低（" + confidence.score() + " 分），建议重点核对特征细节。"
                : "该回答置信度 " + confidence.score() + " 分。";
        Long notifyId = applyPublisherId;
        if (item.getDropPointId() != null) {
            DropPoint applyPoint = dropPointMapper.selectById(item.getDropPointId());
            if (applyPoint != null && applyPoint.getAdminId() != null) {
                notifyId = applyPoint.getAdminId();
            }
        }
        messageService.push(notifyId, "有新的认领申请 · 待你审核",
                applyClaimerName + " 申请认领「" + item.getTitle() + "」。" + confidenceHint
                        + "请核对回答后决定通过或驳回。",
                "CLAIM", item.getId(), apply.getId());

        return ClaimApplyVO.fromEntity(apply, item.getTitle(), item.getClaimQuestion(),
                claimer != null ? claimer.getRealName() : null);
    }

    @Override
    public IPage<ClaimApplyVO> listByItem(Long itemId, Long currentUserId, int page, int size) {
        FoundItem item = foundItemMapper.selectById(itemId);
        if (item == null) {
            throw new BusinessException(404, "物品不存在");
        }
        // 发布人可以看自己那件物品的申请（只读），审批权在物品所在点位的负责人
        if (!canViewClaims(item, currentUserId)) {
            throw new BusinessException(403, "只有该物品的发布人或点位负责人可以查看认领申请");
        }

        LambdaQueryWrapper<ClaimApply> wrapper = new LambdaQueryWrapper<>();
        wrapper.eq(ClaimApply::getItemId, itemId)
                .orderByDesc(ClaimApply::getConfidenceScore)
                .orderByDesc(ClaimApply::getCreatedAt);

        return convertPage(claimApplyMapper.selectPage(new Page<>(page, size), wrapper), item);
    }

    @Override
    public ClaimApplyVO getById(Long id, Long currentUserId) {
        ClaimApply apply = getApplyOrThrow(id);
        FoundItem item = foundItemMapper.selectById(apply.getItemId());

        boolean isClaimer = apply.getClaimerId().equals(currentUserId);
        boolean canReview = item != null && canReviewClaim(item, currentUserId);
        if (!canReview && !isClaimer) {
            throw new BusinessException(403, "无权查看该申请");
        }

        return convertSingle(apply, item);
    }

    @Override
    @Transactional
    public void approve(Long id, Long currentUserId) {
        ClaimApply apply = getApplyOrThrow(id);
        FoundItem item = foundItemMapper.selectById(apply.getItemId());

        if (item == null) {
            throw new BusinessException(404, "物品不存在");
        }
        if (!canReviewClaim(item, currentUserId)) {
            throw new BusinessException(403, "只有点位负责人（或系统管理员）可以审核");
        }
        if (!apply.getApplyStatus().equals(ClaimStatus.PENDING.getCode())) {
            throw new BusinessException(409, "申请当前状态不可审核");
        }
        if (!item.getItemStatus().equals(ItemStatus.PUBLIC.getCode())) {
            throw new BusinessException(409, "物品当前状态不可审核认领");
        }

        // 自审拦截：审核人是发布人时，等于「自己出的题自己判卷」，必须交给别人（管理员可以，但要留痕）
        boolean selfReview = item.getFounderId().equals(currentUserId);
        if (selfReview && !isSysAdmin(currentUserId)) {
            throw new BusinessException(403, "这是你自己送交的物品，不能自己审核认领，请转交系统管理员处理");
        }
        if (selfReview) {
            log.warn("管理员审核自己送交物品（已留痕）：applyId={}, itemId={}, adminId={}",
                    id, item.getId(), currentUserId);
        }

        // 审核权在点位：认领申请由物品所在点位的负责人（或系统管理员）核对答案后通过。
        // 发布人只负责把东西送到点位，不再出题也不再审批；这里只留痕是谁审的，与积分无关。
        boolean proxyReview = !selfReview;
        apply.setReviewedByAdmin(proxyReview ? 1 : 0);

        apply.setApplyStatus(ClaimStatus.APPROVED_WAITING_PICKUP.getCode());
        // 贵重物品进储物柜：通过这一秒才发取件码，没通过的人拿不到
        boolean valuable = item.getIsValuable() != null && item.getIsValuable() == 1;
        if (valuable) {
            apply.setPickupCode(generatePickupCode());
        }
        claimApplyMapper.updateById(apply);

        // 通知申请人：可以去取件了，附站点位置与现场联系人，避免到站找不到人
        DropPoint point = item.getDropPointId() == null ? null : dropPointMapper.selectById(item.getDropPointId());
        User pointAdmin = point == null || point.getAdminId() == null ? null : userMapper.selectById(point.getAdminId());
        StringBuilder content = new StringBuilder();
        content.append("你认领的「").append(item.getTitle()).append("」已审核通过，请到「")
                .append(point == null || point.getName() == null ? "投放点" : point.getName()).append("」取件。");
        if (point != null && point.getLocation() != null && !point.getLocation().isBlank()) {
            content.append("站点位置：").append(point.getLocation()).append("。");
        }
        if (pointAdmin != null) {
            content.append("现场联系：").append(pointAdmin.getRealName() != null && !pointAdmin.getRealName().isBlank()
                    ? pointAdmin.getRealName() : pointAdmin.getUsername());
            if (pointAdmin.getPhone() != null && !pointAdmin.getPhone().isBlank()) {
                content.append("（").append(pointAdmin.getPhone()).append("）");
            }
            content.append("。");
        }
        if (valuable) {
            if (item.getLockerNo() != null && !item.getLockerNo().isBlank()) {
                content.append("贵重物品存放在储物柜 ").append(item.getLockerNo()).append("，取件码：")
                        .append(apply.getPickupCode()).append("（仅你本人可见，到柜输入即可开柜，取件后失效）。");
            } else {
                content.append("贵重物品存放在站点储物柜，取件码：").append(apply.getPickupCode())
                        .append("（仅你本人可见，到站后由负责人带你开柜）。");
            }
        }
        if (proxyReview) {
            content.append("本单由点位负责人核对通过，到站后当面交接即可。");
        }
        content.append("到场请带本人证件，与站点当面核对物品后再签字确认，确认取件后才会发放诚信分；")
                .append("若发现东西不对，直接在「我的认领」点「取消认领」即可，不扣分。");
        messageService.push(apply.getClaimerId(), "认领已通过 · 请到站点取件", content.toString(),
                "CLAIM", item.getId(), apply.getId());

        // 同意一人后，同物品其余待审核申请全部锁定(3)，不再允许新申请，但保留记录待解锁
        LambdaQueryWrapper<ClaimApply> othersWrapper = new LambdaQueryWrapper<>();
        othersWrapper.eq(ClaimApply::getItemId, item.getId())
                .eq(ClaimApply::getApplyStatus, ClaimStatus.PENDING.getCode())
                .ne(ClaimApply::getId, apply.getId());
        List<ClaimApply> othersLocked = claimApplyMapper.selectList(othersWrapper);
        if (!othersLocked.isEmpty()) {
            ClaimApply othersUpdate = new ClaimApply();
            othersUpdate.setApplyStatus(ClaimStatus.LOCKED.getCode());
            claimApplyMapper.update(othersUpdate, othersWrapper);
            // 被暂停的申请人不告知就会一直干等；对方现场退回时这条申请会一并作废，需要重新提交
            for (ClaimApply other : othersLocked) {
                messageService.push(other.getClaimerId(), "你的认领申请已暂停",
                        "物品「" + item.getTitle() + "」已由他人认领审核通过，你的申请暂时无法继续。"
                                + "若对方到场后取消认领，物品会重新回到「公开待认领」，但本次排队申请将一并作废，"
                                + "届时需要你重新提交认领。",
                        "CLAIM", item.getId(), other.getId());
            }
        }

        item.setItemStatus(ItemStatus.CLAIMING.getCode());
        foundItemMapper.updateById(item);
    }

    @Override
    @Transactional
    public void reject(Long id, ClaimRejectRequest request, Long currentUserId) {
        ClaimApply apply = getApplyOrThrow(id);
        FoundItem item = foundItemMapper.selectById(apply.getItemId());

        if (item == null) {
            throw new BusinessException(404, "物品不存在");
        }
        if (!canReviewClaim(item, currentUserId)) {
            throw new BusinessException(403, "只有点位负责人（或系统管理员）可以审核");
        }
        if (!apply.getApplyStatus().equals(ClaimStatus.PENDING.getCode())) {
            throw new BusinessException(409, "申请当前状态不可审核");
        }

        // 自审拦截（与 approve 同一口径）：驳回同样不能由发布人自己下判断
        if (item.getFounderId().equals(currentUserId) && !isSysAdmin(currentUserId)) {
            throw new BusinessException(403, "这是你自己送交的物品，不能自己审核认领，请转交系统管理员处理");
        }

        int newRejectCount = apply.getRejectCount() + 1;
        apply.setRejectReason(request.getRejectReason());
        apply.setRejectCount(newRejectCount);

        if (newRejectCount >= MAX_REJECT_COUNT) {
            apply.setApplyStatus(ClaimStatus.LOCKED.getCode());
        } else {
            apply.setApplyStatus(ClaimStatus.REJECTED.getCode());
        }
        claimApplyMapper.updateById(apply);

        // 驳回必须带原因，否则用户只能反复试错；顺带说清还剩几次机会 / 是否已被锁定
        String rejectReason = request.getRejectReason() == null || request.getRejectReason().isBlank()
                ? "回答与物品特征不符" : request.getRejectReason();
        String remainHint = newRejectCount >= MAX_REJECT_COUNT
                ? "已累计驳回 " + newRejectCount + " 次，该物品的认领资格锁定 24 小时，期间无法再次提交。"
                : "还可再提交 " + (MAX_REJECT_COUNT - newRejectCount) + " 次，请补充更具体的特征描述后重试。";
        messageService.push(apply.getClaimerId(), "认领申请被驳回",
                "你对「" + item.getTitle() + "」的认领申请未通过。驳回原因：" + rejectReason + "。" + remainHint,
                "CLAIM", item.getId(), apply.getId());

        if (item.getItemStatus().equals(ItemStatus.CLAIMING.getCode())) {
            LambdaQueryWrapper<ClaimApply> pendingWrapper = new LambdaQueryWrapper<>();
            pendingWrapper.eq(ClaimApply::getItemId, item.getId())
                    .eq(ClaimApply::getApplyStatus, ClaimStatus.APPROVED_WAITING_PICKUP.getCode());
            if (claimApplyMapper.selectCount(pendingWrapper) == 0) {
                item.setItemStatus(ItemStatus.PUBLIC.getCode());
                foundItemMapper.updateById(item);
            }
        }
    }

    @Override
    @Transactional
    public ClaimApplyVO pickup(Long id, String pickupPhoto, String pickupSignature, Long currentUserId) {
        ClaimApply apply = getApplyOrThrow(id);
        FoundItem item = foundItemMapper.selectById(apply.getItemId());

        if (item == null) {
            throw new BusinessException(404, "物品不存在");
        }
        // 领取确认由失主本人操作（现场找到实物后签字合影）
        if (!apply.getClaimerId().equals(currentUserId)) {
            throw new BusinessException(403, "只有认领人本人可以确认取件");
        }
        if (!apply.getApplyStatus().equals(ClaimStatus.APPROVED_WAITING_PICKUP.getCode())) {
            throw new BusinessException(409, "申请当前状态不可取件");
        }
        // 物品必须仍处于「认领中」才允许交付：丢失待查(8)、待归还(7)、已作废(0)、归档(4) 不能被一次取件覆盖
        if (!item.getItemStatus().equals(ItemStatus.CLAIMING.getCode())) {
            throw new BusinessException(409, "物品当前状态不可交付（仅「认领中」的物品可以确认取件）");
        }
        if (pickupPhoto == null || pickupSignature == null) {
            throw new BusinessException(400, "取件照片和签名不能为空");
        }

        apply.setApplyStatus(ClaimStatus.COMPLETED.getCode());
        apply.setPickupTime(LocalDateTime.now());
        apply.setPickupPhoto(pickupPhoto);
        apply.setPickupSignature(pickupSignature);
        apply.setCreditIssued(1);
        claimApplyMapper.updateById(apply);

        item.setItemStatus(ItemStatus.PICKED_UP.getCode());
        item.setClaimedAt(LocalDateTime.now());
        foundItemMapper.updateById(item);

        // 此前被锁定的其余认领回复统一标记为2认领驳回
        LambdaQueryWrapper<ClaimApply> lockedWrapper = new LambdaQueryWrapper<>();
        lockedWrapper.eq(ClaimApply::getItemId, item.getId())
                .eq(ClaimApply::getApplyStatus, ClaimStatus.LOCKED.getCode());
        List<ClaimApply> lockedBeforePickup = claimApplyMapper.selectList(lockedWrapper);
        ClaimApply lockedUpdate = new ClaimApply();
        lockedUpdate.setApplyStatus(ClaimStatus.REJECTED.getCode());
        claimApplyMapper.update(lockedUpdate, lockedWrapper);

        // 取件成功即结束排队：每个被作废的人都收到通知，避免申请无声消失
        for (ClaimApply lockedApply : lockedBeforePickup) {
            messageService.push(lockedApply.getClaimerId(), "本次认领申请已作废 · 物品已交付他人",
                    "「" + item.getTitle() + "」已按核对通过的那笔申请完成交付，你此前的排队申请随之作废"
                            + "（不记驳回次数、不扣诚信分）。如该物品后续重新公开，可再次提交认领。",
                    "CLAIM", item.getId(), lockedApply.getId());
        }

        Long publisherId = item.getActualFounderId() != null ? item.getActualFounderId() : item.getFounderId();
        // 发布人拾获奖励按「成交」结算，但同一件物品同时只允许存在一笔未回滚的 +3：
        // 首次成交正常发放；上一次成交被判无效（领错 / 冒领 / 其他）并已回滚后，
        // 真失主再次认领属于新的一次有效成交，重新结算 +3；未被回滚则不再重复发放。
        if (!creditService.hasLivePickupReward(publisherId, item.getId())) {
            creditService.issueCreditOnce(publisherId, PICKUP_ISSUE_CREDIT, "PICKUP_ISSUE",
                    item.getId(), apply.getId(), "失主取件完成（拾获者）", currentUserId);
        }
        // 认领 +1 只看「本人到场取件」这一个动作，与谁审的无关：
        // 审核本来就在点位，如果再按「谁审的」来扣分，等于所有认领人都拿不到这一分。
        creditService.issueCreditOnce(apply.getClaimerId(), CLAIMANT_CREDIT, "PICKUP_ISSUE",
                item.getId(), apply.getId(), "失主取件完成（认领者）", currentUserId);

        // 转发人额外奖励1分：转发到寻物启事且最终认领成功
        Long forwarderId = item.getForwarderId();
        if (forwarderId != null
                && !forwarderId.equals(publisherId)
                && !forwarderId.equals(apply.getClaimerId())) {
            creditService.issueCreditOnce(forwarderId, 1, "FORWARD_REWARD",
                    item.getId(), apply.getId(), "招领转发至寻物启事，最终认领成功", currentUserId);
        }

        // 取件完成要通知发布人：东西确实交出去了、奖励到账了，不必自己刷物品状态
        User pickedUser = userMapper.selectById(apply.getClaimerId());
        String pickedName = pickedUser == null ? "认领人"
                : (pickedUser.getRealName() != null && !pickedUser.getRealName().isBlank()
                ? pickedUser.getRealName() : pickedUser.getUsername());
        DropPoint pickedPoint = item.getDropPointId() == null ? null : dropPointMapper.selectById(item.getDropPointId());
        String pickedPointName = pickedPoint == null || pickedPoint.getName() == null ? "投放点" : pickedPoint.getName();
        messageService.push(publisherId, "物品已取走 · 拾获奖励已到账",
                "你发布的「" + item.getTitle() + "」已由 " + pickedName + " 在「" + pickedPointName + "」确认取件，"
                        + "取件照片与签名已存档，拾获奖励 +3 已计入你的诚信分。"
                        + "如怀疑此人是冒领，可在物品详情发起「被冒领」申诉，系统会通知站点核对监控。",
                "CLAIM", item.getId(), apply.getId());

        return convertSingle(apply, item);
    }

    @Override
    @Transactional
    public int releaseStalePickups(int days) {
        java.time.LocalDateTime deadline = java.time.LocalDateTime.now().minusDays(days);
        List<ClaimApply> stale = claimApplyMapper.selectList(new LambdaQueryWrapper<ClaimApply>()
                .eq(ClaimApply::getApplyStatus, ClaimStatus.APPROVED_WAITING_PICKUP.getCode())
                .lt(ClaimApply::getCreatedAt, deadline));
        int released = 0;
        for (ClaimApply a : stale) {
            FoundItem item = foundItemMapper.selectById(a.getItemId());
            if (item == null || item.getItemStatus() == null) {
                continue;
            }
            // 只释放仍停在「认领中」的：已交付、已丢失、已归档的一律不碰
            if (item.getItemStatus() != ItemStatus.CLAIMING.getCode()) {
                continue;
            }
            a.setApplyStatus(ClaimStatus.REJECTED.getCode());
            a.setRejectReason("超过 " + days + " 天未到站取件，本次认领自动作废，物品已重新公开");
            claimApplyMapper.updateById(a);

            item.setItemStatus(ItemStatus.PUBLIC.getCode());
            item.setClaimedAt(null);
            foundItemMapper.updateById(item);

            // 超期释放同样是一次「重新公开」，把匹配的寻物启事作者捞回来提醒
            republishNoticeMatcher.onItemRepublished(item);

            if (a.getClaimerId() != null) {
                messageService.push(a.getClaimerId(), "超期未取件 · 本次认领作废",
                        "「" + item.getTitle() + "」审核通过后超过 " + days + " 天没人到站取件，本次认领已自动作废（不扣诚信分）。"
                                + "物品已重新公开，需要的话可以重新提交申请。",
                        "CLAIM", item.getId(), a.getId());
            }
            released++;
        }
        if (released > 0) {
            log.info("超期未取件释放：{} 单已作废，物品重新公开并已回捞寻物启事", released);
        }
        return released;
    }

    @Override
    @Transactional
    public int reconcileClosedItemApplies() {
        List<ClaimApply> open = claimApplyMapper.selectList(new LambdaQueryWrapper<ClaimApply>()
                .in(ClaimApply::getApplyStatus, ClaimStatus.PENDING.getCode(),
                        ClaimStatus.LOCKED.getCode(), ClaimStatus.APPROVED_WAITING_PICKUP.getCode()));
        int closed = 0;
        for (ClaimApply a : open) {
            FoundItem item = foundItemMapper.selectById(a.getItemId());
            if (item == null || item.getItemStatus() == null) {
                continue;
            }
            int st = item.getItemStatus();
            boolean itemClosed = st == ItemStatus.VOIDED.getCode()
                    || st == ItemStatus.ARCHIVED.getCode()
                    || st == ItemStatus.EXPIRED.getCode();
            // 待取件还有一条死路：物品已经不在这条申请的「认领中」状态上（给了别人 / 又判丢）
            boolean pickupDead = a.getApplyStatus().equals(ClaimStatus.APPROVED_WAITING_PICKUP.getCode())
                    && st != ItemStatus.CLAIMING.getCode();
            if (!itemClosed && !pickupDead) {
                continue;
            }
            a.setApplyStatus(ClaimStatus.REJECTED.getCode());
            a.setRejectReason(itemClosed
                    ? "物品已下架/归档，本次认领自动终止（不扣诚信分）"
                    : "物品状态已变化，本次待取件自动终止（不扣诚信分）");
            claimApplyMapper.updateById(a);
            if (a.getClaimerId() != null) {
                messageService.push(a.getClaimerId(), "认领已自动终止 · 物品状态变了",
                        "「" + item.getTitle() + "」已经下架或转为其他状态，这条申请不会再等下去，已自动终止，不扣诚信分。"
                                + "如果东西还在，可以重新提交申请。",
                        "CLAIM", item.getId(), a.getId());
            }
            closed++;
        }
        return closed;
    }

    @Override
    @Transactional
    public void cancelPickup(Long id, Long currentUserId) {
        ClaimApply apply = getApplyOrThrow(id);
        FoundItem item = foundItemMapper.selectById(apply.getItemId());

        if (item == null) {
            throw new BusinessException(404, "物品不存在");
        }
        // 现场取消认领由失主本人操作
        if (!apply.getClaimerId().equals(currentUserId)) {
            throw new BusinessException(403, "只有认领人本人可以取消认领");
        }
        if (!apply.getApplyStatus().equals(ClaimStatus.APPROVED_WAITING_PICKUP.getCode())) {
            throw new BusinessException(409, "只有已同意待取件的申请可以取消");
        }
        // 物品已由站点处理（丢失待查/待归还/已作废/归档/已被放回公开池）时，现场取消不能再动物品状态，
        // 但也不能把申请人卡住：直接终止该条申请，让「待取件」闭环，物品状态完全保持原样
        if (!item.getItemStatus().equals(ItemStatus.CLAIMING.getCode())) {
            apply.setApplyStatus(ClaimStatus.REJECTED.getCode());
            apply.setRejectCount(0);
            apply.setRejectReason("实物已由站点处理，本次认领终止（未发生交付）");
            claimApplyMapper.updateById(apply);

            messageService.push(apply.getClaimerId(), "本次认领已终止 · 实物已由站点处理",
                    "你待取件的「" + item.getTitle() + "」已由站点处理，当前不在交付流程中，"
                            + "本次认领予以终止：不生成纠纷、不扣诚信分，也不会发放任何奖励。"
                            + "若你已拿到与描述不符的物品，请在「我的认领」发起「物品不符」申诉。",
                    "CLAIM", item.getId(), apply.getId());
            return;
        }

        // 该条回复变2驳回，wrong_try_count清零（现场核对失败不视为恶意答错）
        apply.setApplyStatus(ClaimStatus.REJECTED.getCode());
        apply.setRejectCount(0);
        // 但要记「现场取消」次数：占着位置到站又不要，满 2 次该物品对他关闭 24 小时
        int cancelCount = (apply.getCancelCount() == null ? 0 : apply.getCancelCount()) + 1;
        apply.setCancelCount(cancelCount);
        boolean cancelLocked = cancelCount >= CANCEL_LOCK_THRESHOLD;
        if (cancelLocked) {
            apply.setCancelLockedUntil(LocalDateTime.now().plusHours(CANCEL_LOCK_HOURS));
        }
        claimApplyMapper.updateById(apply);

        // 排队锁（因他人被审核通过而临时锁定）一律作废：与「取件成功后其余锁定单全部作废」同一结论。
        // 物品退回公开后，谁想认领就重新提交，不把别人没被审核过的申请直接推回待审核。
        // 只有「答错满 3 次」的惩罚性锁定不属于排队，不能被一次取消放出，保持锁定并单独通知。
        LambdaQueryWrapper<ClaimApply> lockedWrapper = new LambdaQueryWrapper<>();
        lockedWrapper.eq(ClaimApply::getItemId, item.getId())
                .eq(ClaimApply::getApplyStatus, ClaimStatus.LOCKED.getCode());
        List<ClaimApply> lockedList = claimApplyMapper.selectList(lockedWrapper);

        List<ClaimApply> voidedApplies = new java.util.ArrayList<>();
        List<ClaimApply> stillLocked = new java.util.ArrayList<>();
        List<Long> voidIds = new java.util.ArrayList<>();
        for (ClaimApply lockedApply : lockedList) {
            int rejectCount = lockedApply.getRejectCount() == null ? 0 : lockedApply.getRejectCount();
            if (rejectCount >= MAX_REJECT_COUNT) {
                stillLocked.add(lockedApply);
            } else {
                voidedApplies.add(lockedApply);
                voidIds.add(lockedApply.getId());
            }
        }
        if (!voidIds.isEmpty()) {
            LambdaQueryWrapper<ClaimApply> voidWrapper = new LambdaQueryWrapper<>();
            voidWrapper.in(ClaimApply::getId, voidIds);
            ClaimApply voidUpdate = new ClaimApply();
            voidUpdate.setApplyStatus(ClaimStatus.REJECTED.getCode());
            voidUpdate.setRejectReason("原认领人现场取消，物品已重新公开；本次申请作废，如需认领请重新提交");
            claimApplyMapper.update(voidUpdate, voidWrapper);

            // 每个被作废的排队人都要单独收到通知，否则他只看到「锁定中」突然消失
            for (ClaimApply voided : voidedApplies) {
                messageService.push(voided.getClaimerId(), "你的认领申请已作废 · 物品重新公开",
                        "「" + item.getTitle() + "」的原认领人现场取消，物品已重新回到「公开待认领」。"
                                + "你此前的排队申请已作废（不记驳回次数、不扣诚信分），如需认领请重新提交。",
                        "CLAIM", item.getId(), voided.getId());
            }
        }

        // 队列已清空，物品直接退回公开待认领
        item.setItemStatus(ItemStatus.PUBLIC.getCode());
        foundItemMapper.updateById(item);

        // 物品重新公开 → 回捞仍在进行中的寻物启事，提醒曾经丢过这件东西的人
        republishNoticeMatcher.onItemRepublished(item);

        // 取消方本人也要知道「再取消一次会锁 24 小时」，否则他只会遇到一次莫名其妙的 409
        messageService.push(apply.getClaimerId(),
                cancelLocked ? "已取消认领 · 该物品对你锁定 24 小时" : "已取消认领",
                cancelLocked
                        ? "你已在「" + item.getTitle() + "」现场取消 " + cancelCount + " 次认领，"
                        + "该物品对你关闭认领 " + CANCEL_LOCK_HOURS + " 小时（防止占着位置又不到场），到期后可重新申请。"
                        : "本次认领已取消，不记驳回次数、不扣诚信分，物品已重新公开。"
                        + "注意：同一物品现场取消满 " + CANCEL_LOCK_THRESHOLD + " 次，会对你的认领关闭 "
                        + CANCEL_LOCK_HOURS + " 小时。",
                "CLAIM", item.getId(), apply.getId());

        // 有东西重新回到「可认领/待审核」，必须让招领人知道，否则他会以为东西已经给出去了
        Long publisherId = item.getActualFounderId() != null ? item.getActualFounderId() : item.getFounderId();
        User claimer = userMapper.selectById(currentUserId);
        String claimerName = claimer == null ? "认领人"
                : (claimer.getRealName() != null && !claimer.getRealName().isBlank()
                ? claimer.getRealName() : claimer.getUsername());
        DropPoint point = item.getDropPointId() == null ? null : dropPointMapper.selectById(item.getDropPointId());
        String pointName = point == null || point.getName() == null ? "投放点" : point.getName();

        String stateForPublisher = "实物未离站，仍在「" + pointName + "」，该招领已重新回到「公开待认领」；"
                + "同物品其余排队申请已一并作废，有新申请时点位会替你核对。";
        String stateForPoint = "该招领已重新回到「公开待认领」，同物品其余排队申请已作废，可继续接收新申请。";

        messageService.push(publisherId, "取件人现场取消 · 招领重新公开",
                claimerName + " 在「" + pointName + "」取件时发现拿错了东西，已现场取消本次认领（不生成纠纷、不扣诚信分，"
                        + "也还没有发放任何奖励）。" + stateForPublisher + "物品归属不变，仍为你发布。",
                "CLAIM", item.getId(), apply.getId());

        if (point != null && point.getAdminId() != null) {
            messageService.push(point.getAdminId(), "取件人现场取消 · 实物未离站",
                    "招领「" + item.getTitle() + "」的取件人 " + claimerName + " 在现场核对后取消了认领，" +
                    "请确认实物仍在原存放位置、未被带走。" + stateForPoint,
                    "CLAIM", item.getId(), apply.getId());
        }

        // 被作废的排队申请人要知道：这不算他答错，也不会记驳回次数，想要就重新提交
        for (ClaimApply voided : voidedApplies) {
            messageService.push(voided.getClaimerId(), "你的认领申请已作废 · 物品重新公开",
                    "物品「" + item.getTitle() + "」的原认领人现场退回，实物未离站，该物品已重新回到「公开待认领」。"
                            + "你此前的排队申请已作废（不记驳回次数、不影响诚信分），如需认领请重新提交。",
                    "CLAIM", item.getId(), voided.getId());
        }

        // 仍在惩罚性锁定中的申请人也要说明清楚，别以为这次取消把自己也放出来了
        for (ClaimApply lockedApply : stillLocked) {
            int rejectCount = lockedApply.getRejectCount() == null ? 0 : lockedApply.getRejectCount();
            messageService.push(lockedApply.getClaimerId(), "你的认领申请仍处于锁定",
                    "物品「" + item.getTitle() + "」本次现场取消不影响你的锁定状态：你已因回答不符被驳回 "
                            + rejectCount + " 次，需自最后一次驳回起满 " + LOCK_HOURS + " 小时才能再次申请。",
                    "CLAIM", item.getId(), lockedApply.getId());
        }
    }

    @Override
    public IPage<ClaimApplyVO> listMy(Long currentUserId, int page, int size) {
        LambdaQueryWrapper<ClaimApply> wrapper = new LambdaQueryWrapper<>();
        wrapper.eq(ClaimApply::getClaimerId, currentUserId)
                .orderByDesc(ClaimApply::getCreatedAt);

        return convertPage(claimApplyMapper.selectPage(new Page<>(page, size), wrapper), null);
    }

    @Override
    public IPage<ClaimApplyVO> listForReview(Long currentUserId, Integer status, int page, int size) {
        User user = userMapper.selectById(currentUserId);
        if (user == null || (user.getRole() != UserRole.SYS_ADMIN && user.getRole() != UserRole.POINT_ADMIN)) {
            throw new BusinessException(403, "仅管理员可以查看待审核认领");
        }

        LambdaQueryWrapper<ClaimApply> wrapper = new LambdaQueryWrapper<>();
        if (status != null) {
            wrapper.eq(ClaimApply::getApplyStatus, status);
        }
        List<Long> itemIds = reviewableItemIds(user);
        if (itemIds != null) {
            if (itemIds.isEmpty()) {
                return new Page<>(page, size);
            }
            wrapper.in(ClaimApply::getItemId, itemIds);
        }
        wrapper.orderByDesc(ClaimApply::getCreatedAt);

        return convertPage(claimApplyMapper.selectPage(new Page<>(page, size), wrapper), null);
    }

    /**
     * 每日清理残留的锁定申请（与用户重新提交时的懒解锁保持同一套规则）：
     * 1. 物品仍在「认领中」且驳回不足 3 次 → 不动，正等取件；
     * 2. 物品已回到「公开」且驳回不足 3 次 → 作废（与现场取消、取件成功的结论一致，如需认领重新提交）；
     * 3. 物品已不可认领（取走/作废/丢失/归档等），或驳回满 3 次且过 24h → 关闭为「驳回」，
     *    满 3 次的把计数清零，并推送具体原因。
     */
    @Override
    @Transactional
    public int releaseStaleLocks() {
        List<ClaimApply> lockedApplies = claimApplyMapper.selectList(
                new LambdaQueryWrapper<ClaimApply>()
                        .eq(ClaimApply::getApplyStatus, ClaimStatus.LOCKED.getCode()));
        if (lockedApplies.isEmpty()) {
            return 0;
        }

        List<Long> itemIds = lockedApplies.stream()
                .map(ClaimApply::getItemId).filter(Objects::nonNull).distinct().toList();
        Map<Long, FoundItem> itemMap = itemIds.isEmpty() ? Map.of()
                : foundItemMapper.selectBatchIds(itemIds).stream()
                        .collect(Collectors.toMap(FoundItem::getId, i -> i, (a, b) -> a));

        int handled = 0;
        for (ClaimApply apply : lockedApplies) {
            FoundItem item = apply.getItemId() == null ? null : itemMap.get(apply.getItemId());
            int rejectCount = apply.getRejectCount() == null ? 0 : apply.getRejectCount();
            int itemStatus = item == null || item.getItemStatus() == null ? -1 : item.getItemStatus();
            // 惩罚性锁定是否已满 24h（updatedAt 缺失按已到期处理，避免永久卡死）
            boolean lockExpired = apply.getUpdatedAt() == null
                    || !apply.getUpdatedAt().plusHours(LOCK_HOURS).isAfter(LocalDateTime.now());
            String itemTitle = item == null || item.getTitle() == null ? "该物品" : "「" + item.getTitle() + "」";

            // 情况 1：物品仍在认领中 → 正常等待取件，不动
            if (itemStatus == ItemStatus.CLAIMING.getCode()
                    && (rejectCount < MAX_REJECT_COUNT || !lockExpired)) {
                continue;
            }

            // 情况 2：物品回到公开、且不是惩罚性锁定 → 作废（与现场取消、取件成功保持同一结论）
            if (itemStatus == ItemStatus.PUBLIC.getCode() && rejectCount < MAX_REJECT_COUNT) {
                apply.setApplyStatus(ClaimStatus.REJECTED.getCode());
                apply.setRejectReason("物品已重新公开，本次排队申请作废；如需认领请重新提交");
                claimApplyMapper.updateById(apply);
                messageService.push(apply.getClaimerId(), "你的认领申请已作废 · 物品重新公开",
                        itemTitle + "已重新回到「公开待认领」，你此前的排队申请已作废（不记驳回次数、不影响诚信分），"
                                + "如需认领请重新提交。",
                        "CLAIM", apply.getItemId(), apply.getId());
                handled++;
                continue;
            }

            // 情况 2'：物品回到公开，但驳回满 3 次且未满 24h → 惩罚期未结束，保持锁定
            if (itemStatus == ItemStatus.PUBLIC.getCode() && !lockExpired) {
                continue;
            }

            // 情况 3：关闭申请。先按物品真实状态给原因（用户更关心「东西去哪了」），
            // 只有物品本身仍可认领、纯粹是惩罚期到期时才用次数文案，避免「物品已被他人取走」却提示「可重新提交」
            String closeReason;
            if (rejectCount >= MAX_REJECT_COUNT) {
                apply.setRejectCount(0);
            }
            if (itemStatus == ItemStatus.PICKED_UP.getCode()) {
                closeReason = itemTitle + "已被他人取走，本次认领无法继续。若你到站发现拿到的是别人的东西，"
                        + "可在「我的认领」发起纠纷申诉。";
            } else if (itemStatus == ItemStatus.CLAIMING.getCode()) {
                closeReason = itemTitle + "已由他人认领审核通过（正待取件），你的申请已关闭；"
                        + "若对方到场后取消认领，物品会重新公开，可再次申请。";
            } else if (itemStatus == ItemStatus.VOIDED.getCode()) {
                closeReason = itemTitle + "已作废下架，不再开放认领。";
            } else if (itemStatus == ItemStatus.RETURNING.getCode()) {
                closeReason = itemTitle + "正在「待归还」处理中（纠纷核验或站点收回），本次认领已结束。";
            } else if (itemStatus == ItemStatus.LOST.getCode()) {
                closeReason = itemTitle + "已被标记为「丢失待查」，认领通道关闭。";
            } else if (itemStatus == ItemStatus.ARCHIVED.getCode()) {
                closeReason = itemTitle + "已归档，不再开放认领。";
            } else if (itemStatus == ItemStatus.EXPIRED.getCode()) {
                closeReason = itemTitle + "已超期下架，不再开放认领。";
            } else if (itemStatus == ItemStatus.PENDING_PLACEMENT.getCode()) {
                closeReason = itemTitle + "尚未正式投放，本次认领已结束。";
            } else if (itemStatus < 0) {
                closeReason = "关联物品已不存在，本次认领已关闭。";
            } else if (rejectCount >= MAX_REJECT_COUNT) {
                closeReason = "你已因回答不符被驳回 " + MAX_REJECT_COUNT + " 次，锁定 "
                        + LOCK_HOURS + " 小时已到期；本次申请已关闭，可重新提交并认真核对物品特征。";
            } else {
                closeReason = itemTitle + "当前不在认领流程中，本次认领已关闭。";
            }

            apply.setApplyStatus(ClaimStatus.REJECTED.getCode());
            apply.setRejectReason("系统清理：物品已不可认领");
            claimApplyMapper.updateById(apply);
            messageService.push(apply.getClaimerId(), "认领申请已关闭", closeReason,
                    "CLAIM", apply.getItemId(), apply.getId());
            handled++;
        }

        return handled;
    }

    /**
     * 审核时限催办：待审申请满 24 小时开始催，第一次提醒点位负责人，第 2、3 次升级提醒全体系统管理员。
     * 单笔最多 3 次、同一个 24 小时窗口内只催一次，避免每小时的定时任务把人刷爆。
     */
    @Override
    @Transactional
    public int escalatePendingReviews() {
        LocalDateTime now = LocalDateTime.now();
        List<ClaimApply> pending = claimApplyMapper.selectList(new LambdaQueryWrapper<ClaimApply>()
                .eq(ClaimApply::getApplyStatus, ClaimStatus.PENDING.getCode())
                .le(ClaimApply::getCreatedAt, now.minusHours(REVIEW_SLA_HOURS))
                .orderByAsc(ClaimApply::getCreatedAt));
        if (pending.isEmpty()) {
            return 0;
        }

        List<User> sysAdmins = userMapper.selectList(new LambdaQueryWrapper<User>()
                .eq(User::getRole, UserRole.SYS_ADMIN));

        int count = 0;
        for (ClaimApply apply : pending) {
            int reminded = apply.getReviewRemindCount() == null ? 0 : apply.getReviewRemindCount();
            if (reminded >= REVIEW_MAX_REMIND) {
                continue;
            }
            if (apply.getReviewRemindedAt() != null
                    && apply.getReviewRemindedAt().plusHours(REVIEW_SLA_HOURS).isAfter(now)) {
                continue;
            }
            FoundItem item = foundItemMapper.selectById(apply.getItemId());
            if (item == null) {
                continue;
            }

            DropPoint point = item.getDropPointId() == null ? null : dropPointMapper.selectById(item.getDropPointId());
            User pointAdmin = point == null || point.getAdminId() == null ? null : userMapper.selectById(point.getAdminId());
            long waited = apply.getCreatedAt() == null ? REVIEW_SLA_HOURS
                    : Duration.between(apply.getCreatedAt(), now).toHours();
            String pointName = point == null || point.getName() == null ? "投放点" : point.getName();
            String claimerName = displayName(apply.getClaimerId());

            apply.setReviewRemindCount(reminded + 1);
            apply.setReviewRemindedAt(now);
            claimApplyMapper.updateById(apply);

            String title;
            String content;
            List<Long> targets;
            if (reminded == 0 && pointAdmin != null) {
                // 第一次：先催真正该审的人
                title = "待你审核 · 已等待 " + waited + " 小时（物品 #" + item.getId() + "）";
                content = claimerName + " 对「" + item.getTitle() + "」的认领申请已经等了 " + waited
                        + " 小时还没结果（SLA " + REVIEW_SLA_HOURS + " 小时）。"
                        + "请在点位工作台的「认领审核」里核对回答后通过或驳回；"
                        + "再拖下去系统会把这件事升级给系统管理员。";
                targets = List.of(pointAdmin.getId());
            } else {
                // 第二次起：升级给管理员，附站点与负责人，方便直接打电话催
                title = "催办 · 认领审核超时（物品 #" + item.getId() + "）";
                content = "站点「" + pointName + "」负责人 " + (pointAdmin == null ? "未分配" : displayName(pointAdmin.getId()))
                        + " 的待审认领已等待 " + waited + " 小时仍未处理（第 " + (reminded + 1) + "/" + REVIEW_MAX_REMIND
                        + " 次催办）。物品「" + item.getTitle() + "」，申请人 " + claimerName + "。"
                        + "可电话催办，必要时由管理员直接代审。";
                targets = sysAdmins.isEmpty()
                        ? (pointAdmin == null ? List.of() : List.of(pointAdmin.getId()))
                        : sysAdmins.stream().map(User::getId).toList();
            }
            for (Long target : targets) {
                messageService.push(target, title, content, "CLAIM_SLA", item.getId(), apply.getId());
            }
            count++;
        }

        if (count > 0) {
            log.info("认领审核 SLA 催办：本次催办 {} 单（SLA={}h，单笔最多{}次）",
                    count, REVIEW_SLA_HOURS, REVIEW_MAX_REMIND);
        }
        return count;
    }

    /**
     * 误领阈值：累计误领满 3 次，且最近一次计次在 24 小时内 → 暂时不允许提交认领。
     * 计次凭证是 credit_log 里的 MISCLAIM_COUNT 流水（0 分，只做事实记录），
     * 所以这里不需要给用户表加字段，也不会因为管理员改分被绕过。
     */
    private void enforceMisclaimLock(Long userId) {
        long misclaims = creditLogMapper.selectCount(new LambdaQueryWrapper<CreditLog>()
                .eq(CreditLog::getUserId, userId)
                .eq(CreditLog::getOperationType, "MISCLAIM_COUNT"));
        if (misclaims < MISCLAIM_LOCK_THRESHOLD) {
            return;
        }
        CreditLog last = creditLogMapper.selectOne(new LambdaQueryWrapper<CreditLog>()
                .eq(CreditLog::getUserId, userId)
                .eq(CreditLog::getOperationType, "MISCLAIM_COUNT")
                .orderByDesc(CreditLog::getCreatedAt)
                .last("LIMIT 1"));
        if (last == null || last.getCreatedAt() == null) {
            return;
        }
        LocalDateTime until = last.getCreatedAt().plusHours(MISCLAIM_LOCK_HOURS);
        if (until.isAfter(LocalDateTime.now())) {
            long remainHours = Duration.between(LocalDateTime.now(), until).toHours() + 1;
            throw new BusinessException(409, "你已累计误领 " + misclaims + " 次，需再等约 " + remainHours
                    + " 小时才能提交新的认领（从最近一次误领计次起算 " + MISCLAIM_LOCK_HOURS + " 小时）。"
                    + "请到站先与站点核对实物特征再领取。");
        }
    }

    private boolean isSysAdmin(Long userId) {
        User user = userMapper.selectById(userId);
        return user != null && user.getRole() == UserRole.SYS_ADMIN;
    }

    private String displayName(Long userId) {
        if (userId == null) {
            return "用户";
        }
        User user = userMapper.selectById(userId);
        if (user == null) {
            return "用户";
        }
        return user.getRealName() != null && !user.getRealName().isBlank()
                ? user.getRealName() : user.getUsername();
    }

    /**
     * 审批权：物品所在投放点的负责人，或系统管理员。
     * 发布人不再参与 —— 防伪问题是点位入库时出的，答案是点位核对的，审批也归点位。
     */
    private boolean canReviewClaim(FoundItem item, Long currentUserId) {
        User user = userMapper.selectById(currentUserId);
        if (user == null) {
            return false;
        }
        if (user.getRole() == UserRole.SYS_ADMIN) {
            return true;
        }
        if (user.getRole() == UserRole.POINT_ADMIN && item.getDropPointId() != null) {
            DropPoint point = dropPointMapper.selectById(item.getDropPointId());
            return point != null && currentUserId.equals(point.getAdminId());
        }
        return false;
    }

    /** 能看申请的人：发布人（只读，知道自己那件有没有人来认）+ 点位负责人 + 系统管理员 */
    private boolean canViewClaims(FoundItem item, Long currentUserId) {
        return item.getFounderId().equals(currentUserId) || canReviewClaim(item, currentUserId);
    }

    /**
     * 待审核列表范围:系统管理员看全部,站点管理员只看自己站点物品。
     */
    private List<Long> reviewableItemIds(User user) {
        if (user.getRole() == UserRole.SYS_ADMIN) {
            return null;
        }
        List<Long> myPointIds = dropPointMapper.selectList(
                new LambdaQueryWrapper<DropPoint>().eq(DropPoint::getAdminId, user.getId()))
                .stream().map(DropPoint::getId).toList();
        if (myPointIds.isEmpty()) {
            return List.of();
        }
        return foundItemMapper.selectList(new LambdaQueryWrapper<FoundItem>()
                        .in(FoundItem::getDropPointId, myPointIds))
                .stream().map(FoundItem::getId).toList();
    }

    private IPage<ClaimApplyVO> convertPage(IPage<ClaimApply> page, FoundItem knownItem) {
        List<ClaimApplyVO> voList = convertList(page.getRecords(), knownItem);
        Page<ClaimApplyVO> voPage = new Page<>(page.getCurrent(), page.getSize(), page.getTotal());
        voPage.setRecords(voList);
        return voPage;
    }

    private List<ClaimApplyVO> convertList(List<ClaimApply> applies, FoundItem knownItem) {
        List<Long> itemIds = knownItem == null
                ? applies.stream().map(ClaimApply::getItemId).filter(Objects::nonNull).distinct().toList()
                : List.of();

        List<Long> claimerIds = applies.stream()
                .map(ClaimApply::getClaimerId)
                .filter(Objects::nonNull)
                .distinct()
                .toList();

        Map<Long, FoundItem> itemMap = knownItem != null
                ? Map.of(knownItem.getId(), knownItem)
                : (itemIds.isEmpty() ? Map.of()
                        : foundItemMapper.selectBatchIds(itemIds).stream()
                                .collect(Collectors.toMap(FoundItem::getId, i -> i)));

        Map<Long, String> claimerNames = claimerIds.isEmpty() ? Map.of()
                : userMapper.selectBatchIds(claimerIds).stream()
                        .collect(Collectors.toMap(User::getId,
                                u -> u.getRealName() == null ? "" : u.getRealName(), (a, b) -> a));

        // 投放点与站点负责人联系方式（认领人到站前可先电话核对）
        List<Long> pointIds = itemMap.values().stream()
                .map(FoundItem::getDropPointId).filter(Objects::nonNull).distinct().toList();
        List<DropPoint> points = pointIds.isEmpty() ? List.of() : dropPointMapper.selectBatchIds(pointIds);
        Map<Long, DropPoint> pointMap = points.stream()
                .collect(Collectors.toMap(DropPoint::getId, p -> p, (a, b) -> a));
        List<Long> pointAdminIds = points.stream()
                .map(DropPoint::getAdminId).filter(Objects::nonNull).distinct().toList();
        Map<Long, User> pointAdmins = pointAdminIds.isEmpty() ? Map.of()
                : userMapper.selectBatchIds(pointAdminIds).stream()
                        .collect(Collectors.toMap(User::getId, u -> u, (a, b) -> a));

        return applies.stream()
                .map(apply -> {
                    FoundItem item = knownItem != null ? knownItem : itemMap.get(apply.getItemId());
                    ClaimApplyVO vo = ClaimApplyVO.fromEntity(
                            apply,
                            item != null ? item.getTitle() : null,
                            item != null ? item.getClaimQuestion() : null,
                            claimerNames.get(apply.getClaimerId()));
                    if (item != null) {
                        vo.setItemStatus(item.getItemStatus());
                        vo.setItemLostAt(item.getLostAt());
                        vo.setItemLostRecoveredAt(item.getLostRecoveredAt());
                        vo.setIsValuable(item.getIsValuable());
                        vo.setLockerNo(item.getLockerNo());
                    }
                    if (item != null && item.getDropPointId() != null) {
                        DropPoint point = pointMap.get(item.getDropPointId());
                        if (point != null) {
                            vo.setDropPointId(point.getId());
                            vo.setDropPointName(point.getName());
                            vo.setDropPointLocation(point.getLocation());
                            User admin = point.getAdminId() == null ? null : pointAdmins.get(point.getAdminId());
                            if (admin != null) {
                                vo.setDropPointAdminName(admin.getRealName());
                                vo.setDropPointAdminPhone(admin.getPhone());
                            }
                        }
                    }
                    return vo;
                })
                .collect(Collectors.toList());
    }

    private ClaimApplyVO convertSingle(ClaimApply apply, FoundItem item) {
        User claimer = userMapper.selectById(apply.getClaimerId());
        ClaimApplyVO vo = ClaimApplyVO.fromEntity(
                apply,
                item != null ? item.getTitle() : null,
                item != null ? item.getClaimQuestion() : null,
                claimer != null ? claimer.getRealName() : null);
        if (item != null) {
            vo.setItemStatus(item.getItemStatus());
            vo.setItemLostAt(item.getLostAt());
            vo.setItemLostRecoveredAt(item.getLostRecoveredAt());
            vo.setIsValuable(item.getIsValuable());
            vo.setLockerNo(item.getLockerNo());
        }
        if (item != null && item.getDropPointId() != null) {
            DropPoint point = dropPointMapper.selectById(item.getDropPointId());
            if (point != null) {
                vo.setDropPointId(point.getId());
                vo.setDropPointName(point.getName());
                vo.setDropPointLocation(point.getLocation());
                if (point.getAdminId() != null) {
                    User admin = userMapper.selectById(point.getAdminId());
                    if (admin != null) {
                        vo.setDropPointAdminName(admin.getRealName());
                        vo.setDropPointAdminPhone(admin.getPhone());
                    }
                }
            }
        }
        return vo;
    }

    /** 6 位取件码：只发一次，避免可猜 */
    private String generatePickupCode() {
        return String.format("%06d", java.util.concurrent.ThreadLocalRandom.current().nextInt(1_000_000));
    }

    private ClaimApply getApplyOrThrow(Long id) {
        ClaimApply apply = claimApplyMapper.selectById(id);
        if (apply == null) {
            throw new BusinessException(404, "认领申请不存在");
        }
        return apply;
    }
}
