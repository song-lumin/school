package com.school.lostfound.service.impl;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.school.lostfound.dto.BatchQuestionRequest;
import com.school.lostfound.dto.CheckRequest;
import com.school.lostfound.dto.DropPointRequest;
import com.school.lostfound.dto.ItemIntakeRequest;
import com.school.lostfound.dto.ItemQuestionRequest;
import com.school.lostfound.dto.LostTakenRequest;
import com.school.lostfound.entity.ClaimApply;
import com.school.lostfound.entity.Dispute;
import com.school.lostfound.entity.DropPoint;
import com.school.lostfound.entity.FoundItem;
import com.school.lostfound.entity.HandInLog;
import com.school.lostfound.entity.SiteLiability;
import com.school.lostfound.entity.User;
import com.school.lostfound.enums.ClaimStatus;
import com.school.lostfound.enums.ItemStatus;
import com.school.lostfound.exception.BusinessException;
import com.school.lostfound.mapper.ClaimApplyMapper;
import com.school.lostfound.mapper.DisputeMapper;
import com.school.lostfound.mapper.DropPointMapper;
import com.school.lostfound.mapper.FoundItemMapper;
import com.school.lostfound.mapper.HandInLogMapper;
import com.school.lostfound.mapper.SiteLiabilityMapper;
import com.school.lostfound.mapper.UserMapper;
import com.school.lostfound.service.CreditService;
import com.school.lostfound.service.DropPointService;
import com.school.lostfound.service.LostRecordService;
import com.school.lostfound.service.MessageService;
import com.school.lostfound.vo.ClaimApplyVO;
import com.school.lostfound.vo.DropPointVO;
import com.school.lostfound.vo.InventoryItemVO;
import com.school.lostfound.vo.LostItemVO;
import com.school.lostfound.vo.SiteLiabilityVO;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.stream.Collectors;

@Slf4j
@Service
@RequiredArgsConstructor
public class DropPointServiceImpl implements DropPointService {

    private static final int CHECK_ISSUE_CREDIT = 1;
    /** 「物品损坏」纠纷类型：损坏件回收后必须作废，绝不重回公开待认领池 */
    private static final String DISPUTE_TYPE_ITEM_DAMAGED = "ITEM_DAMAGED";
    private static final int DISPUTE_STATUS_APPROVED = 1;
    private static final int DISPUTE_STATUS_CREDIT_PENDING = 4;

    private final DropPointMapper dropPointMapper;
    private final UserMapper userMapper;
    private final FoundItemMapper foundItemMapper;
    private final HandInLogMapper handInLogMapper;
    private final ClaimApplyMapper claimApplyMapper;
    private final DisputeMapper disputeMapper;
    private final SiteLiabilityMapper siteLiabilityMapper;
    private final CreditService creditService;
    private final MessageService messageService;
    private final LostRecordService lostRecordService;
    private final com.school.lostfound.mapper.LostRecordMapper lostRecordMapper;

    @Override
    public List<DropPointVO> listAll() {
        List<DropPoint> dropPoints = dropPointMapper.selectList(
                new LambdaQueryWrapper<DropPoint>().orderByAsc(DropPoint::getId));

        List<Long> adminIds = dropPoints.stream()
                .map(DropPoint::getAdminId)
                .filter(Objects::nonNull)
                .distinct()
                .toList();

        Map<Long, User> adminUsers = adminIds.isEmpty() ? Map.of()
                : userMapper.selectBatchIds(adminIds).stream()
                        .collect(Collectors.toMap(User::getId, u -> u, (a, b) -> a));

        return dropPoints.stream()
                .map(dp -> {
                    User admin = adminUsers.get(dp.getAdminId());
                    return DropPointVO.fromEntity(dp,
                            admin == null ? null : admin.getRealName(),
                            admin == null ? null : admin.getPhone(),
                            admin == null ? null : admin.getEmail());
                })
                .collect(Collectors.toList());
    }

    @Override
    public DropPointVO getById(Long id) {
        DropPoint dropPoint = getDropPointOrThrow(id);
        User admin = null;
        if (dropPoint.getAdminId() != null) {
            admin = userMapper.selectById(dropPoint.getAdminId());
        }
        return DropPointVO.fromEntity(dropPoint,
                admin == null ? null : admin.getRealName(),
                admin == null ? null : admin.getPhone(),
                admin == null ? null : admin.getEmail());
    }

    @Override
    @Transactional
    public DropPointVO create(DropPointRequest request) {
        validateAdmin(request.getAdminId());

        DropPoint dropPoint = new DropPoint();
        copyRequest(request, dropPoint);
        dropPoint.setStatus(1);
        dropPointMapper.insert(dropPoint);

        return DropPointVO.fromEntity(dropPoint, null);
    }

    @Override
    @Transactional
    public DropPointVO update(Long id, DropPointRequest request) {
        DropPoint dropPoint = getDropPointOrThrow(id);
        validateAdmin(request.getAdminId());

        copyRequest(request, dropPoint);
        dropPointMapper.updateById(dropPoint);

        return getById(id);
    }

    @Override
    @Transactional
    public void delete(Long id) {
        DropPoint dropPoint = getDropPointOrThrow(id);

        LambdaQueryWrapper<FoundItem> wrapper = new LambdaQueryWrapper<>();
        wrapper.eq(FoundItem::getDropPointId, id)
                .in(FoundItem::getItemStatus,
                        ItemStatus.PUBLIC.getCode(),
                        ItemStatus.CLAIMING.getCode(),
                        // 站内还有实物或有待线下动作的件也不能停站：否则没人认领/确认归还/处置，流程悬空
                        ItemStatus.PICKED_UP.getCode(),
                        ItemStatus.PENDING_PLACEMENT.getCode(),
                        ItemStatus.RETURNING.getCode(),
                        ItemStatus.LOST.getCode(),
                        ItemStatus.EXPIRED.getCode());
        if (foundItemMapper.selectCount(wrapper) > 0) {
            throw new BusinessException(409,
                    "站点下还有未闭环的物品（待投放/认领中/已取件/待归还/丢失待查/超期），请先处理完再停用");
        }

        dropPoint.setStatus(0);
        dropPointMapper.updateById(dropPoint);
    }

    @Override
    public List<FoundItem> getPendingItems(Long dropPointId, Long operatorId) {
        assertPointOperator(dropPointId, operatorId);

        // 巡检清单包含两类：
        // 1. 公开待认领(1)但hand_in_status≠2：正常待巡检
        // 2. 已取件(3)但hand_in_status=1：失主已在巡检前领取，需核对凭证后补发1分
        LambdaQueryWrapper<FoundItem> wrapper = new LambdaQueryWrapper<>();
        wrapper.eq(FoundItem::getDropPointId, dropPointId)
                .and(w -> w
                        .nested(n -> n.eq(FoundItem::getItemStatus, ItemStatus.PUBLIC.getCode())
                                .apply("id NOT IN (SELECT item_id FROM hand_in_log WHERE drop_point_id = {0} AND hand_in_status = 2)", dropPointId))
                        .or(n -> n.eq(FoundItem::getItemStatus, ItemStatus.PICKED_UP.getCode())
                                .apply("id IN (SELECT item_id FROM hand_in_log WHERE drop_point_id = {0} AND hand_in_status = 1)", dropPointId))
                )
                .orderByDesc(FoundItem::getPublishedAt);
        return foundItemMapper.selectList(wrapper);
    }

    @Override
    public List<ClaimApplyVO> getPendingPickups(Long dropPointId, Long operatorId) {
        assertPointOperator(dropPointId, operatorId);

        LambdaQueryWrapper<FoundItem> itemWrapper = new LambdaQueryWrapper<>();
        itemWrapper.eq(FoundItem::getDropPointId, dropPointId)
                .eq(FoundItem::getItemStatus, ItemStatus.CLAIMING.getCode());
        List<FoundItem> claimingItems = foundItemMapper.selectList(itemWrapper);
        if (claimingItems.isEmpty()) {
            return List.of();
        }

        List<Long> itemIds = claimingItems.stream().map(FoundItem::getId).toList();
        LambdaQueryWrapper<ClaimApply> applyWrapper = new LambdaQueryWrapper<>();
        applyWrapper.in(ClaimApply::getItemId, itemIds)
                .eq(ClaimApply::getApplyStatus, ClaimStatus.APPROVED_WAITING_PICKUP.getCode())
                .orderByDesc(ClaimApply::getCreatedAt);
        List<ClaimApply> applies = claimApplyMapper.selectList(applyWrapper);

        Map<Long, String> itemTitles = claimingItems.stream()
                .collect(Collectors.toMap(FoundItem::getId, FoundItem::getTitle));
        List<Long> claimerIds = applies.stream()
                .map(ClaimApply::getClaimerId)
                .filter(Objects::nonNull)
                .distinct()
                .toList();
        Map<Long, String> claimerNames = claimerIds.isEmpty() ? Map.of()
                : userMapper.selectBatchIds(claimerIds).stream()
                        .collect(Collectors.toMap(User::getId,
                                u -> u.getRealName() == null ? "" : u.getRealName(), (a, b) -> a));

        return applies.stream()
                .map(apply -> ClaimApplyVO.fromEntity(
                        apply,
                        itemTitles.get(apply.getItemId()),
                        null,
                        claimerNames.get(apply.getClaimerId())))
                .collect(Collectors.toList());
    }

    @Override
    @Transactional
    public void checkItem(Long dropPointId, CheckRequest request, Long operatorId) {
        DropPoint dropPoint = getDropPointOrThrow(dropPointId);
        assertPointOperator(dropPointId, operatorId);

        FoundItem item = foundItemMapper.selectById(request.getItemId());
        if (item == null) {
            throw new BusinessException(404, "物品不存在");
        }
        if (!dropPointId.equals(item.getDropPointId())) {
            throw new BusinessException(400, "物品不属于该站点");
        }

        LambdaQueryWrapper<HandInLog> logWrapper = new LambdaQueryWrapper<>();
        logWrapper.eq(HandInLog::getItemId, item.getId());
        HandInLog handInLog = handInLogMapper.selectOne(logWrapper);

        if (handInLog == null || !handInLog.getHandInStatus().equals(1)) {
            throw new BusinessException(409, "物品未交物或已巡检");
        }

        handInLog.setHandInStatus(2);
        handInLog.setCheckedAt(LocalDateTime.now());
        handInLog.setCheckedBy(operatorId);
        handInLog.setCheckNote(request.getCheckNote());
        handInLog.setCreditIssued(1);
        handInLog.setCreditIssuedAt(LocalDateTime.now());
        handInLogMapper.updateById(handInLog);

        Long publisherId = item.getActualFounderId() != null ? item.getActualFounderId() : item.getFounderId();
        creditService.issueCredit(publisherId, CHECK_ISSUE_CREDIT, "CHECK_ISSUE",
                item.getId(), null, "物品巡检通过", operatorId);
    }
    @Override
    @Transactional
    public String returnIn(Long dropPointId, Long itemId, Long operatorId) {
        DropPoint dropPoint = getDropPointOrThrow(dropPointId);
        assertPointOperator(dropPointId, operatorId);

        FoundItem item = foundItemMapper.selectById(itemId);
        if (item == null) {
            throw new BusinessException(404, "物品不存在");
        }
        if (!dropPointId.equals(item.getDropPointId())) {
            throw new BusinessException(400, "物品不属于该站点");
        }
        if (!item.getItemStatus().equals(ItemStatus.RETURNING.getCode())) {
            throw new BusinessException(409, "只有「待归还」的物品可以确认入库");
        }

        // 优先读定责时落库的处置结论：站点给结论、系统执行后写进 site_dispose，
        // 不再靠「有没有 ITEM_DAMAGED 工单」反查，避免站点处置与工单类型两套口径打架
        Dispute latestVerdict = disputeMapper.selectOne(new LambdaQueryWrapper<Dispute>()
                .eq(Dispute::getItemId, itemId)
                .in(Dispute::getStatus, DISPUTE_STATUS_APPROVED, DISPUTE_STATUS_CREDIT_PENDING)
                .orderByDesc(Dispute::getId)
                .last("LIMIT 1"));
        String disposed = latestVerdict == null ? null : latestVerdict.getSiteDispose();
        // 损坏案的结论去向写的是「待归还」（等站点把实物收回来），但入库这一秒必须作废：
        // 只看 site_dispose 会把 RETURNING 当成「重新公开」，把坏件又扔回公开池
        boolean damagedDispute = latestVerdict != null
                && DISPUTE_TYPE_ITEM_DAMAGED.equals(latestVerdict.getDisputeType());
        boolean damagedVerdict = damagedDispute
                || "VOIDED".equalsIgnoreCase(disposed)
                || (disposed == null && disputeMapper.selectCount(new LambdaQueryWrapper<Dispute>()
                .eq(Dispute::getItemId, itemId)
                .eq(Dispute::getDisputeType, DISPUTE_TYPE_ITEM_DAMAGED)
                .eq(Dispute::getStatus, DISPUTE_STATUS_APPROVED)) > 0);

        com.baomidou.mybatisplus.core.conditions.update.LambdaUpdateWrapper<FoundItem> updateWrapper =
                new com.baomidou.mybatisplus.core.conditions.update.LambdaUpdateWrapper<>();
        updateWrapper.eq(FoundItem::getId, itemId)
                .set(FoundItem::getItemStatus,
                        damagedVerdict ? ItemStatus.VOIDED.getCode() : ItemStatus.PUBLIC.getCode());
        if (damagedVerdict) {
            updateWrapper.set(FoundItem::getTakedownReason, "纠纷定责：物品损坏，作废不再重新公开")
                    .set(FoundItem::getTakedownAt, LocalDateTime.now())
                    .set(FoundItem::getTakedownBy, operatorId);
        } else {
            updateWrapper.set(FoundItem::getClaimedAt, null)
                    // 重新公开即重新计时：不重置的话，发布已超 7 天的易腐件放回后会被当晚的超期任务直接归档
                    .set(FoundItem::getPublishedAt, LocalDateTime.now())
                    .set(FoundItem::getExpireWarningSent, 0);
        }
        foundItemMapper.update(null, updateWrapper);

        Long publisherId = item.getActualFounderId() != null ? item.getActualFounderId() : item.getFounderId();

        ClaimApply lastApply = claimApplyMapper.selectOne(new LambdaQueryWrapper<ClaimApply>()
                .eq(ClaimApply::getItemId, itemId)
                .eq(ClaimApply::getCreditRollback, 1)
                .orderByDesc(ClaimApply::getId)
                .last("LIMIT 1"));

        if (damagedVerdict) {
            messageService.push(publisherId, "损坏件已作废 · 不再重新公开",
                    "你的招领物品「" + item.getTitle() + "」经「物品损坏」定责后，已由「" + dropPoint.getName()
                            + "」确认收回并作废归档。损坏件不会再进入公开待认领池，也不会再次对外开放认领；"
                            + "物品归属仍为你，如另有完好副本可重新发布。",
                    "RETURN", item.getId(), null);
            if (lastApply != null) {
                messageService.push(lastApply.getClaimerId(), "损坏物品已收回 · 作废归档",
                        "物品「" + item.getTitle() + "」已由「" + dropPoint.getName()
                                + "」确认收回。因该件已定责为「物品损坏」，不会再重新公开待认领，本次流程到此结束。感谢你把物品送回站点。",
                        "RETURN", item.getId(), lastApply.getId());
            }
            log.info("损坏件入库作废：itemId={}, dropPointId={}, operator={}", itemId, dropPointId, operatorId);
            return "VOIDED";
        }

        // 归还入库后通知双方：物品归属不变，已重新公开待认领
        messageService.push(publisherId, "物品已归还入库 · 重新公开待认领",
                "你的招领物品「" + item.getTitle() + "」已被误领人送回「" + dropPoint.getName()
                        + "」并由站点确认入库，现重新公开待认领。此前被判无效的成交若已回滚拾获奖励，真失主再次认领取件时会重新结算；下一位认领人仍会正常获得认领奖励。物品归属仍为你。",
                "RETURN", item.getId(), null);

        if (lastApply != null) {
            messageService.push(lastApply.getClaimerId(), "物品已收回 · 感谢归还",
                    "物品「" + item.getTitle() + "」已由「" + dropPoint.getName()
                            + "」确认收回入库，并重新公开待认领。感谢你把物品送回站点。",
                    "RETURN", item.getId(), lastApply.getId());
        }
        return "PUBLIC";
    }

    @Override
    @Transactional
    public String lostRecovered(Long dropPointId, Long itemId, Long operatorId) {
        DropPoint dropPoint = getDropPointOrThrow(dropPointId);
        assertPointOperator(dropPointId, operatorId);
        FoundItem item = getLostItemAtPoint(dropPointId, itemId);

        if (item.getLostRecoveredAt() != null) {
            throw new BusinessException(409, "该物品已经标记过找回，无需重复操作");
        }

        // 找回只是把丢失管理的状态改成「已找回」：物品不再重新公开、不重开线上认领，
        // 实物由失主线下联系站点取回（演示口径：找回只需改状态，不产生新的认领流程）
        foundItemMapper.update(null, new com.baomidou.mybatisplus.core.conditions.update.LambdaUpdateWrapper<FoundItem>()
                .eq(FoundItem::getId, itemId)
                .set(FoundItem::getLostRecoveredAt, LocalDateTime.now()));

        Long publisherId = item.getActualFounderId() != null ? item.getActualFounderId() : item.getFounderId();
        messageService.push(publisherId, "丢失件已找回 · 请线下取回",
                "此前判为「丢失待查」的物品「" + item.getTitle() + "」已由「" + dropPoint.getName()
                        + "」找回。物品不再重新公开、也不再走线上认领，请直接联系站点约定时间取回。",
                "RETURN", item.getId(), null);

        // 因丢失被终止的每一笔申请都要收到结果，不能只通知最近一条
        notifyLossTerminated(item, "丢失件已找回 · 请线下联系站点",
                "物品「" + item.getTitle() + "」已由「" + dropPoint.getName()
                        + "」找回。你不需要在系统里重新申请，直接联系站点约定时间取回即可。");
        lostRecordService.onRecovered(itemId, operatorId);
        log.info("丢失件标记找回（线下自取）：itemId={}, dropPointId={}, operator={}", itemId, dropPointId, operatorId);
        return "RECOVERED";
    }

    @Override
    @Transactional
    public String lostConfirmed(Long dropPointId, Long itemId, Long operatorId) {
        DropPoint dropPoint = getDropPointOrThrow(dropPointId);
        assertPointOperator(dropPointId, operatorId);
        FoundItem item = getLostItemAtPoint(dropPointId, itemId);

        com.baomidou.mybatisplus.core.conditions.update.LambdaUpdateWrapper<FoundItem> updateWrapper =
                new com.baomidou.mybatisplus.core.conditions.update.LambdaUpdateWrapper<>();
        updateWrapper.eq(FoundItem::getId, itemId)
                .set(FoundItem::getItemStatus, ItemStatus.ARCHIVED.getCode())
                .set(FoundItem::getTakedownReason, "丢失待查已确认：实物未能找回，归档结束")
                .set(FoundItem::getTakedownAt, LocalDateTime.now())
                .set(FoundItem::getTakedownBy, operatorId);
        foundItemMapper.update(null, updateWrapper);

        Long publisherId = item.getActualFounderId() != null ? item.getActualFounderId() : item.getFounderId();
        messageService.push(publisherId, "丢失件已确认丢失 · 归档结束",
                "物品「" + item.getTitle() + "」经「" + dropPoint.getName()
                        + "」核查确认未能找回，已归档结束，不再公开待认领。该件此前已认定非你责任，诚信分不受影响。",
                "RETURN", item.getId(), null);

        notifyLossTerminated(item, "丢失件已确认丢失 · 本单结束",
                "物品「" + item.getTitle() + "」经「" + dropPoint.getName()
                        + "」核查确认未能找回，已归档结束。你此次认领已终止，不影响你的诚信分；若后续有人送回，站点会另行通知。");
        lostRecordService.onClosed(itemId, operatorId, "ARCHIVED", "点位核实确认找不回，物品归档");
        log.info("丢失件确认丢失归档：itemId={}, dropPointId={}, operator={}", itemId, dropPointId, operatorId);
        return "ARCHIVED";
    }

    @Override
    @Transactional
    public String lostTaken(Long itemId, Long operatorId, LostTakenRequest request) {
        FoundItem item = foundItemMapper.selectById(itemId);
        if (item == null) {
            throw new BusinessException(404, "物品不存在");
        }
        if (item.getItemStatus() == null || item.getItemStatus() != ItemStatus.LOST.getCode()) {
            throw new BusinessException(409, "只有还挂在丢失清单里的物品才需要做取走登记");
        }
        if (item.getLostRecoveredAt() == null) {
            throw new BusinessException(409, "先点「找回」，再登记失主取走");
        }
        if (item.getTakenAt() != null) {
            throw new BusinessException(409, "这件已经登记过取走，无需重复操作");
        }

        User operator = userMapper.selectById(operatorId);
        boolean isSysAdmin = operator != null
                && operator.getRole() == com.school.lostfound.enums.UserRole.SYS_ADMIN;
        if (!isSysAdmin) {
            DropPoint point = item.getDropPointId() == null
                    ? null : dropPointMapper.selectById(item.getDropPointId());
            if (point == null || !operatorId.equals(point.getAdminId())) {
                throw new BusinessException(403, "只能登记本站点物品的取走");
            }
        }

        // 现场登记的实际取走人：指定了平台用户，就把认领 +1 结算给他；
        // 没指定才退回「因丢失被终止的那条申请」的认领人。
        Long takerUserId = request == null ? null : request.getTakerUserId();
        String takerName = request == null || isBlank(request.getTakerName())
                ? null : request.getTakerName().trim();
        String handoverNote = request == null || isBlank(request.getHandoverNote())
                ? null : request.getHandoverNote().trim();
        if (takerUserId != null) {
            User taker = userMapper.selectById(takerUserId);
            if (taker == null) {
                throw new BusinessException(400, "登记的取走人账号不存在");
            }
            if (takerName == null) {
                takerName = isBlank(taker.getRealName()) ? taker.getUsername() : taker.getRealName();
            }
        }

        LocalDateTime now = LocalDateTime.now();
        foundItemMapper.update(null,
                new com.baomidou.mybatisplus.core.conditions.update.LambdaUpdateWrapper<FoundItem>()
                        .eq(FoundItem::getId, itemId)
                        .set(FoundItem::getTakenAt, now)
                        .set(FoundItem::getTakenBy, operatorId));

        Long publisherId = item.getActualFounderId() != null
                ? item.getActualFounderId() : item.getFounderId();
        // 拾获 +3 按「成交」口径结算：同一件只发一笔未回滚的 +3
        if (publisherId != null && !creditService.hasLivePickupReward(publisherId, itemId)) {
            creditService.issueCreditOnce(publisherId, 3, "PICKUP_ISSUE", itemId, null,
                    "丢失件找回并交给失主（拾获者）", operatorId);
        }

        // 认领 +1 只给真正把东西拿走的那一位：一条申请只结算一次，不能既拿跑空补偿又拿成交分
        ClaimApply lastApply = lostTerminatedApplyOfItem(itemId);
        Long awardUserId = takerUserId != null ? takerUserId
                : (lastApply == null ? null : lastApply.getClaimerId());
        boolean awardOnTerminatedApply = lastApply != null && awardUserId != null
                && awardUserId.equals(lastApply.getClaimerId());
        if (awardUserId != null) {
            boolean compensated = creditService.hasCredit(awardUserId, itemId, "LOST_VISIT");
            // 管理员代审过的单不重复结算（避免自己给自己发分）
            boolean proxyReviewed = awardOnTerminatedApply && lastApply.getReviewedByAdmin() != null
                    && lastApply.getReviewedByAdmin() == 1;
            if (!compensated && !proxyReviewed) {
                creditService.issueCreditOnce(awardUserId, 1, "PICKUP_ISSUE", itemId,
                        awardOnTerminatedApply ? lastApply.getId() : null,
                        takerUserId != null ? "丢失件找回后取回（现场登记的失主）" : "丢失件找回后取回（认领者）",
                        operatorId);
            }
            messageService.push(awardUserId, "物品已取走 · 这一单结束",
                    "「" + item.getTitle() + "」已由站点确认交付，取走时间与经办人已记账。"
                            + (compensated
                            ? "你此前已收到跑空补偿 +1，按「一件只结算一次」不再重复发分。"
                            : proxyReviewed
                            ? "该单为管理员代审，按规则不重复结算认领分。"
                            : "本次认领 +1 已计入你的诚信分。"),
                    "RETURN", item.getId(), awardOnTerminatedApply ? lastApply.getId() : null);
        }

        // 被终止的申请人如果不是这次来取的人，也要给结果，别让他一直等
        if (lastApply != null && lastApply.getClaimerId() != null
                && !lastApply.getClaimerId().equals(awardUserId)) {
            messageService.push(lastApply.getClaimerId(), "物品已由他人取走 · 本单结束",
                    "「" + item.getTitle() + "」已由站点现场核对证件后交给登记的失主，本次取走不计入你的认领，"
                            + "你的诚信分不受影响。如你仍认为物品属于你，可在「我的认领」对该件发起申诉。",
                    "RETURN", item.getId(), lastApply.getId());
        }

        if (publisherId != null && !publisherId.equals(operatorId)) {
            messageService.push(publisherId, "丢失件已交付失主 · 拾获奖励已结算",
                    "「" + item.getTitle() + "」已由站点确认交给失主"
                            + (takerName == null ? "" : "（取走人：" + takerName + "）")
                            + "，取走时间与经办人已记账，这一单到此结束。"
                            + "拾获奖励 +3 按「一件只结算一次」发放，不重复计分。",
                    "RETURN", item.getId(), null);
        }

        lostRecordService.onTaken(itemId, operatorId, takerUserId, takerName, handoverNote);
        log.info("丢失件取走登记：itemId={}, takerUserId={}, takerName={}, operator={}",
                itemId, takerUserId, takerName, operatorId);
        return "TAKEN";
    }

    /** 这件物品上最后一条「因丢失被终止」的申请（交付给谁只认它） */
    private ClaimApply lostTerminatedApplyOfItem(Long itemId) {
        return claimApplyMapper.selectOne(new LambdaQueryWrapper<ClaimApply>()
                .eq(ClaimApply::getItemId, itemId)
                .eq(ClaimApply::getApplyStatus, ClaimStatus.REJECTED.getCode())
                .like(ClaimApply::getRejectReason, "物品丢失")
                .orderByDesc(ClaimApply::getId)
                .last("LIMIT 1"));
    }

    /** 因「丢失」被终止的申请（驳回原因里带物品丢失）：结果要通知到每一位申请人 */
    private void notifyLossTerminated(FoundItem item, String title, String content) {
        List<ClaimApply> terminated = claimApplyMapper.selectList(new LambdaQueryWrapper<ClaimApply>()
                .eq(ClaimApply::getItemId, item.getId())
                .eq(ClaimApply::getApplyStatus, ClaimStatus.REJECTED.getCode())
                .like(ClaimApply::getRejectReason, "物品丢失"));
        for (ClaimApply a : terminated) {
            if (a.getClaimerId() == null) {
                continue;
            }
            messageService.push(a.getClaimerId(), title, content, "RETURN", item.getId(), a.getId());
        }
    }

    /** 校验物品属于该站点且当前状态确实是「丢失待查」 */
    private FoundItem getLostItemAtPoint(Long dropPointId, Long itemId) {
        FoundItem item = foundItemMapper.selectById(itemId);
        if (item == null) {
            throw new BusinessException(404, "物品不存在");
        }
        if (!dropPointId.equals(item.getDropPointId())) {
            throw new BusinessException(400, "物品不属于该站点");
        }
        if (!item.getItemStatus().equals(ItemStatus.LOST.getCode())) {
            throw new BusinessException(409, "只有「丢失待查」的物品需要这样收尾");
        }
        return item;
    }

    /** 该物品最近一条认领申请（把「找到 / 确认丢失」的结果通知到当事人） */
    private ClaimApply latestApplyOfItem(Long itemId) {
        return claimApplyMapper.selectOne(new LambdaQueryWrapper<ClaimApply>()
                .eq(ClaimApply::getItemId, itemId)
                .orderByDesc(ClaimApply::getId)
                .last("LIMIT 1"));
    }

    /**
     * 认定「站点保管不当」：只生成线下赔偿 / 督办记录并通知站点负责人。
     * 站点是管理方，不进学生诚信分，所以这里一行 credit 都不发也不扣。
     */
    @Override
    @Transactional
    public SiteLiabilityVO flagSiteCustody(Long itemId, String description, Long operatorId) {
        User operator = userMapper.selectById(operatorId);
        if (operator == null || operator.getRole() != com.school.lostfound.enums.UserRole.SYS_ADMIN) {
            throw new BusinessException(403, "只有系统管理员可以认定站点保管责任");
        }
        FoundItem item = foundItemMapper.selectById(itemId);
        if (item == null) {
            throw new BusinessException(404, "物品不存在");
        }
        if (item.getLostAt() == null) {
            throw new BusinessException(409, "只有判为丢失的物品才涉及站点保管责任");
        }
        if (siteLiabilityMapper.selectCount(new LambdaQueryWrapper<SiteLiability>()
                .eq(SiteLiability::getItemId, itemId)
                .eq(SiteLiability::getStatus, 0)) > 0) {
            throw new BusinessException(409, "该物品已有督办单在处置中，无需重复认定");
        }

        DropPoint point = item.getDropPointId() == null ? null : dropPointMapper.selectById(item.getDropPointId());
        Dispute lastDispute = disputeMapper.selectOne(new LambdaQueryWrapper<Dispute>()
                .eq(Dispute::getItemId, itemId)
                .orderByDesc(Dispute::getId)
                .last("LIMIT 1"));

        SiteLiability record = new SiteLiability();
        record.setItemId(itemId);
        record.setDisputeId(lastDispute == null ? null : lastDispute.getId());
        record.setPointId(item.getDropPointId());
        record.setPointName(point == null ? null : point.getName());
        record.setPointAdminId(point == null ? null : point.getAdminId());
        record.setFaultType("CUSTODY");
        record.setDescription(description == null || description.isBlank()
                ? "物品在站保管期间被他人拿走，站点保管措施不到位，记入线下赔偿与督办"
                : description.trim());
        record.setStatus(0);
        record.setCreatedBy(operatorId);
        siteLiabilityMapper.insert(record);

        if (point != null && point.getAdminId() != null) {
            messageService.push(point.getAdminId(), "站点保管督办 · 物品丢失",
                    "物品「" + item.getTitle() + "」在站保管期间被他人拿走，系统已记入站点督办（单号 #" + record.getId()
                            + "，不计学生诚信分）：请说明保管经过，完成赔偿或整改后，在「丢失管理」里标记已处置。",
                    "SITE_LIABILITY", itemId, null);
        }
        log.info("站点保管督办：itemId={}, pointId={}, recordId={}, operator={}",
                itemId, record.getPointId(), record.getId(), operatorId);
        return toLiabilityVO(record, item.getTitle());
    }

    @Override
    public List<SiteLiabilityVO> listSiteLiabilities(Integer status, Long operatorId) {
        User operator = userMapper.selectById(operatorId);
        boolean isSysAdmin = operator != null
                && operator.getRole() == com.school.lostfound.enums.UserRole.SYS_ADMIN;

        LambdaQueryWrapper<SiteLiability> wrapper = new LambdaQueryWrapper<>();
        if (status != null) {
            wrapper.eq(SiteLiability::getStatus, status);
        }
        if (!isSysAdmin) {
            List<Long> myPointIds = dropPointMapper.selectList(
                            new LambdaQueryWrapper<DropPoint>().eq(DropPoint::getAdminId, operatorId))
                    .stream().map(DropPoint::getId).toList();
            if (myPointIds.isEmpty()) {
                return List.of();
            }
            wrapper.in(SiteLiability::getPointId, myPointIds);
        }
        // 待处置的排前面
        wrapper.orderByAsc(SiteLiability::getStatus).orderByDesc(SiteLiability::getId);
        List<SiteLiability> rows = siteLiabilityMapper.selectList(wrapper);
        if (rows.isEmpty()) {
            return List.of();
        }

        List<Long> itemIds = rows.stream().map(SiteLiability::getItemId).filter(Objects::nonNull).distinct().toList();
        Map<Long, String> titles = itemIds.isEmpty() ? Map.of()
                : foundItemMapper.selectBatchIds(itemIds).stream()
                        .collect(Collectors.toMap(FoundItem::getId, FoundItem::getTitle, (a, b) -> a));
        return rows.stream().map(r -> toLiabilityVO(r, titles.get(r.getItemId()))).toList();
    }

    @Override
    @Transactional
    public void resolveSiteLiability(Long id, String note, Long operatorId) {
        SiteLiability record = siteLiabilityMapper.selectById(id);
        if (record == null) {
            throw new BusinessException(404, "督办单不存在");
        }
        if (record.getStatus() != null && record.getStatus() == 1) {
            throw new BusinessException(409, "该督办单已经处置完成");
        }

        User operator = userMapper.selectById(operatorId);
        boolean isSysAdmin = operator != null
                && operator.getRole() == com.school.lostfound.enums.UserRole.SYS_ADMIN;
        boolean isPointOwner = false;
        if (record.getPointId() != null) {
            DropPoint point = dropPointMapper.selectById(record.getPointId());
            isPointOwner = point != null && point.getAdminId() != null && point.getAdminId().equals(operatorId);
        }
        if (!isSysAdmin && !isPointOwner) {
            throw new BusinessException(403, "只有系统管理员或该站点负责人可以处置督办单");
        }

        record.setStatus(1);
        record.setHandleNote(note == null || note.isBlank()
                ? "站点已说明保管经过并完成赔偿 / 整改"
                : note.trim());
        record.setHandledBy(operatorId);
        record.setHandledAt(LocalDateTime.now());
        siteLiabilityMapper.updateById(record);

        if (record.getCreatedBy() != null && !record.getCreatedBy().equals(operatorId)) {
            messageService.push(record.getCreatedBy(), "站点督办已处置",
                    "站点「" + (record.getPointName() == null ? "" : record.getPointName()) + "」的督办单 #" + id
                            + " 已标记处置完成：" + record.getHandleNote(),
                    "SITE_LIABILITY", record.getItemId(), null);
        }
        log.info("站点督办处置完成：id={}, operator={}", id, operatorId);
    }

    private SiteLiabilityVO toLiabilityVO(SiteLiability record, String itemTitle) {
        SiteLiabilityVO vo = new SiteLiabilityVO();
        vo.setId(record.getId());
        vo.setItemId(record.getItemId());
        vo.setItemTitle(itemTitle);
        vo.setDisputeId(record.getDisputeId());
        vo.setPointId(record.getPointId());
        vo.setPointName(record.getPointName());
        vo.setFaultType(record.getFaultType());
        vo.setDescription(record.getDescription());
        vo.setStatus(record.getStatus());
        vo.setHandleNote(record.getHandleNote());
        vo.setHandledAt(record.getHandledAt());
        vo.setCreatedAt(record.getCreatedAt());
        return vo;
    }

    @Override
    public List<LostItemVO> listLostItems(String state, Long operatorId) {
        User operator = userMapper.selectById(operatorId);
        boolean isSysAdmin = operator != null
                && operator.getRole() == com.school.lostfound.enums.UserRole.SYS_ADMIN;

        LambdaQueryWrapper<FoundItem> wrapper = new LambdaQueryWrapper<>();
        wrapper.isNotNull(FoundItem::getLostAt).orderByDesc(FoundItem::getLostAt);
        if (!isSysAdmin) {
            // 站点管理员只能看自己名下站点的丢失件；系统管理员看全校
            List<Long> myPointIds = dropPointMapper.selectList(
                            new LambdaQueryWrapper<DropPoint>().eq(DropPoint::getAdminId, operatorId))
                    .stream().map(DropPoint::getId).toList();
            if (myPointIds.isEmpty()) {
                return List.of();
            }
            wrapper.in(FoundItem::getDropPointId, myPointIds);
        }
        List<FoundItem> items = foundItemMapper.selectList(wrapper);
        if (items.isEmpty()) {
            return List.of();
        }

        Map<Long, String> pointNames = new java.util.HashMap<>();
        for (DropPoint p : dropPointMapper.selectList(null)) {
            pointNames.put(p.getId(), p.getName());
        }
        Map<Long, String> userNames = new java.util.HashMap<>();
        for (User u : userMapper.selectList(null)) {
            userNames.put(u.getId(), u.getUsername());
        }
        // 每件物品最近一条纠纷：丢失管理里可以直接跳回工单
        Map<Long, Dispute> lastDispute = new java.util.HashMap<>();
        List<Long> itemIds = items.stream().map(FoundItem::getId).toList();
        for (Dispute d : disputeMapper.selectList(new LambdaQueryWrapper<Dispute>()
                .in(Dispute::getItemId, itemIds).orderByAsc(Dispute::getId))) {
            if (d.getItemId() != null) {
                lastDispute.put(d.getItemId(), d);
            }
        }
        // 站点保管督办：同一件可能有历史单，优先展示还在处置中的那张
        Map<Long, SiteLiability> liabilityMap = new java.util.HashMap<>();
        for (SiteLiability l : siteLiabilityMapper.selectList(new LambdaQueryWrapper<SiteLiability>()
                .in(SiteLiability::getItemId, itemIds).orderByAsc(SiteLiability::getId))) {
            SiteLiability prev = liabilityMap.get(l.getItemId());
            boolean pendingWins = prev != null && prev.getStatus() != null && prev.getStatus() == 1
                    && l.getStatus() != null && l.getStatus() == 0;
            if (prev == null || pendingWins) {
                liabilityMap.put(l.getItemId(), l);
            }
        }

        String st = state == null || state.isBlank() ? "all" : state.trim().toLowerCase();
        // 丢失档案：清单上直接显示失主、通知次数、取走人，不用点开才知道
        Map<Long, com.school.lostfound.entity.LostRecord> recordMap = new java.util.HashMap<>();
        for (com.school.lostfound.entity.LostRecord r : lostRecordMapper.selectList(
                new LambdaQueryWrapper<com.school.lostfound.entity.LostRecord>()
                        .in(com.school.lostfound.entity.LostRecord::getItemId, itemIds))) {
            recordMap.put(r.getItemId(), r);
        }
        List<LostItemVO> out = new java.util.ArrayList<>();
        for (FoundItem item : items) {
            boolean recovered = item.getLostRecoveredAt() != null;
            boolean closed = !recovered && item.getItemStatus() != null
                    && item.getItemStatus().equals(ItemStatus.ARCHIVED.getCode());
            if ("pending".equals(st) && (recovered || closed)) {
                continue;
            }
            if ("recovered".equals(st) && !recovered) {
                continue;
            }
            if ("closed".equals(st) && !closed) {
                continue;
            }

            LostItemVO vo = new LostItemVO();
            vo.setId(item.getId());
            vo.setTitle(item.getTitle());
            vo.setCategory(item.getCategory());
            if (item.getImages() != null && !item.getImages().isEmpty()) {
                vo.setCoverImage(item.getImages().get(0));
            }
            vo.setItemStatus(item.getItemStatus());
            vo.setPointId(item.getDropPointId());
            vo.setPointName(pointNames.get(item.getDropPointId()));
            vo.setLostAt(item.getLostAt());
            vo.setLostRecoveredAt(item.getLostRecoveredAt());
            vo.setTakedownAt(item.getTakedownAt());
            vo.setTakedownReason(item.getTakedownReason());
            vo.setTakenAt(item.getTakenAt());
            vo.setLostRemindAt(item.getLostRemindAt());
            vo.setAutoArchivedAt(item.getAutoArchivedAt());
            Long founderId = item.getActualFounderId() != null ? item.getActualFounderId() : item.getFounderId();
            vo.setFounderName(userNames.get(founderId));
            Dispute d = lastDispute.get(item.getId());
            if (d != null) {
                vo.setDisputeId(d.getId());
                vo.setDisputeStatus(d.getStatus());
                vo.setSiteVerdict(d.getSiteVerdict());
            }
            SiteLiability liability = liabilityMap.get(item.getId());
            if (liability != null) {
                vo.setLiabilityId(liability.getId());
                vo.setLiabilityStatus(liability.getStatus());
            }
            com.school.lostfound.entity.LostRecord record = recordMap.get(item.getId());
            if (record != null) {
                vo.setRecordId(record.getId());
                vo.setOwnerUserId(record.getOwnerUserId());
                vo.setOwnerName(record.getOwnerName() != null ? record.getOwnerName()
                        : userNames.get(record.getOwnerUserId()));
                vo.setOwnerPhone(record.getOwnerPhone());
                vo.setContactChannel(record.getContactChannel());
                vo.setNotifyCount(record.getNotifyCount());
                vo.setTakerName(record.getTakerName());
                vo.setCloseType(record.getCloseType());
            }
            out.add(vo);
        }
        // 未找回的排最前，同类按判为丢失的时间倒序
        out.sort((a, b) -> {
            boolean ar = a.getLostRecoveredAt() != null;
            boolean br = b.getLostRecoveredAt() != null;
            if (ar != br) {
                return ar ? 1 : -1;
            }
            LocalDateTime t1 = a.getLostAt() == null ? LocalDateTime.MIN : a.getLostAt();
            LocalDateTime t2 = b.getLostAt() == null ? LocalDateTime.MIN : b.getLostAt();
            return t2.compareTo(t1);
        });
        return out;
    }

    @Override
    public List<InventoryItemVO> getInventory(Long dropPointId, Long operatorId) {
        assertPointOperator(dropPointId, operatorId);

        LambdaQueryWrapper<FoundItem> wrapper = new LambdaQueryWrapper<>();
        wrapper.eq(FoundItem::getDropPointId, dropPointId)
                .orderByDesc(FoundItem::getPublishedAt);
        List<FoundItem> items = foundItemMapper.selectList(wrapper);
        if (items.isEmpty()) {
            return List.of();
        }

        List<Long> itemIds = items.stream().map(FoundItem::getId).toList();

        LambdaQueryWrapper<HandInLog> logWrapper = new LambdaQueryWrapper<>();
        logWrapper.in(HandInLog::getItemId, itemIds);
        Map<Long, HandInLog> logMap = handInLogMapper.selectList(logWrapper).stream()
                .collect(Collectors.toMap(HandInLog::getItemId, l -> l, (a, b) -> a));

        List<Long> founderIds = items.stream()
                .map(i -> i.getActualFounderId() != null ? i.getActualFounderId() : i.getFounderId())
                .filter(Objects::nonNull).distinct().toList();
        Map<Long, String> founderNames = founderIds.isEmpty() ? Map.of()
                : userMapper.selectBatchIds(founderIds).stream()
                        .collect(Collectors.toMap(User::getId,
                                u -> u.getRealName() == null ? "" : u.getRealName(), (a, b) -> a));

        LambdaQueryWrapper<ClaimApply> claimWrapper = new LambdaQueryWrapper<>();
        claimWrapper.in(ClaimApply::getItemId, itemIds)
                .eq(ClaimApply::getApplyStatus, 1);
        Map<Long, ClaimApply> successClaimMap = claimApplyMapper.selectList(claimWrapper).stream()
                .collect(Collectors.toMap(ClaimApply::getItemId, c -> c, (a, b) -> a));
        Map<Long, String> claimerMap = new java.util.HashMap<>();
        successClaimMap.forEach((itemId, c) -> {
            if (c.getClaimerId() != null) {
                User u = userMapper.selectById(c.getClaimerId());
                claimerMap.put(itemId, u != null ? u.getRealName() : null);
            }
        });

        return items.stream().map(i -> {
            InventoryItemVO vo = new InventoryItemVO();
            vo.setItem(i);
            HandInLog log = logMap.get(i.getId());
            if (log != null) {
                vo.setHandInStatus(log.getHandInStatus());
                vo.setHandInAt(log.getHandedInAt());
                vo.setCheckedAt(log.getCheckedAt());
                vo.setCheckNote(log.getCheckNote());
                vo.setCreditIssued(log.getCreditIssued());
            } else {
                vo.setHandInStatus(0);
            }
            Long fid = i.getActualFounderId() != null ? i.getActualFounderId() : i.getFounderId();
            vo.setFounderName(founderNames.get(fid));
            vo.setClaimerName(claimerMap.get(i.getId()));
            ClaimApply sc = successClaimMap.get(i.getId());
            if (sc != null) vo.setPickupTime(sc.getPickupTime());
            return vo;
        }).collect(Collectors.toList());
    }

    @Override
    @Transactional
    public void intakeItem(Long dropPointId, Long itemId, ItemIntakeRequest request, Long operatorId) {
        DropPoint dropPoint = getDropPointOrThrow(dropPointId);
        assertPointOperator(dropPointId, operatorId);

        FoundItem item = foundItemMapper.selectById(itemId);
        if (item == null) {
            throw new BusinessException(404, "物品不存在");
        }
        if (!dropPointId.equals(item.getDropPointId())) {
            throw new BusinessException(400, "物品不属于该站点");
        }
        if (!item.getItemStatus().equals(ItemStatus.PENDING_PLACEMENT.getCode())) {
            throw new BusinessException(409, "只有待入库的物品可以做入库核验");
        }

        // 出题是这一环的核心：没有问题和答案，谁都能凭一句「这是我的」来领，
        // 所以宁可卡住，也不允许「先公开、题目以后再补」。
        String question = request.getClaimQuestion() == null ? "" : request.getClaimQuestion().trim();
        String answer = request.getReferenceAnswer() == null ? "" : request.getReferenceAnswer().trim();
        if (question.isEmpty() || answer.isEmpty()) {
            throw new BusinessException(400, "请先填好防伪问题和答案，再入库公开");
        }

        boolean valuable = request.getIsValuable() != null && request.getIsValuable() == 1;
        String lockerNo = request.getLockerNo() == null ? null : request.getLockerNo().trim();
        if (valuable && (lockerNo == null || lockerNo.isEmpty())) {
            throw new BusinessException(400, "贵重物品要登记储物柜编号，认领通过后凭码开柜");
        }

        Long actualFounderId = request.getActualFounderId();
        if (actualFounderId != null && !actualFounderId.equals(item.getFounderId())) {
            if (userMapper.selectById(actualFounderId) == null) {
                throw new BusinessException(404, "实际拾获者不存在");
            }
        } else {
            actualFounderId = null;
        }

        // 每周 3 条公开额度：真正进公开池的时刻是入库，所以额度在这里校验
        Long rewardOwner = actualFounderId != null ? actualFounderId : item.getFounderId();
        checkPublicQuota(rewardOwner);

        String category = request.getCategory() == null ? null : request.getCategory().trim();
        if (category != null && !category.isEmpty()) {
            item.setCategory(category);
        }
        item.setClaimQuestion(question);
        item.setReferenceAnswer(answer);
        item.setIsValuable(valuable ? 1 : 0);
        item.setLockerNo(valuable ? lockerNo : null);
        if (actualFounderId != null) {
            item.setActualFounderId(actualFounderId);
        }
        if (request.getPerishable() != null) {
            item.setPerishable(request.getPerishable());
        }
        item.setItemStatus(ItemStatus.PUBLIC.getCode());
        foundItemMapper.updateById(item);

        // hand_in_log: 1(已送到) → 2(已入库核对)。入库即完成核对，不必再单独跑一遍巡检
        LambdaQueryWrapper<HandInLog> logWrapper = new LambdaQueryWrapper<>();
        logWrapper.eq(HandInLog::getItemId, item.getId());
        HandInLog handInLog = handInLogMapper.selectOne(logWrapper);
        if (handInLog == null) {
            handInLog = new HandInLog();
            handInLog.setItemId(item.getId());
            handInLog.setDropPointId(dropPointId);
            handInLog.setHandedInAt(LocalDateTime.now());
        }
        handInLog.setHandInStatus(2);
        handInLog.setCheckedAt(LocalDateTime.now());
        handInLog.setCheckedBy(operatorId);
        handInLog.setCheckNote("入库核验通过");
        handInLog.setCreditIssued(1);
        handInLog.setCreditIssuedAt(LocalDateTime.now());
        if (handInLog.getId() == null) {
            handInLogMapper.insert(handInLog);
        } else {
            handInLogMapper.updateById(handInLog);
        }

        // 发布奖励 +1：与旧「巡检通过」同一口径，只是时点前移到入库核对
        creditService.issueCreditOnce(rewardOwner, CHECK_ISSUE_CREDIT, "CHECK_ISSUE",
                item.getId(), null, "物品入库核验通过" + (valuable ? "（贵重物品已入柜）" : ""), operatorId);

        if (!rewardOwner.equals(operatorId)) {
            messageService.push(rewardOwner, "招领已入库公开",
                    "你送来的「" + item.getTitle() + "」已在「" + dropPoint.getName()
                            + "」完成入库核验，现在对失主公开了。发布奖励 +1 已到账，失主取件后还有 +3 拾获奖励。",
                    "INTAKE", item.getId(), null);
        }
        log.info("入库核验：itemId={}, pointId={}, valuable={}, operator={}",
                itemId, dropPointId, valuable, operatorId);
    }

    @Override
    @Transactional
    public void updateQuestion(Long dropPointId, Long itemId, ItemQuestionRequest request, Long operatorId) {
        getDropPointOrThrow(dropPointId);
        assertPointOperator(dropPointId, operatorId);

        FoundItem item = foundItemMapper.selectById(itemId);
        if (item == null) {
            throw new BusinessException(404, "物品不存在");
        }
        if (!dropPointId.equals(item.getDropPointId())) {
            throw new BusinessException(400, "物品不属于该站点");
        }
        // 只有「在站公开」才谈得上改题：待入库(6) 走入库核验，认领中(2) 已经有人答完题在等取件
        if (!item.getItemStatus().equals(ItemStatus.PUBLIC.getCode())) {
            throw new BusinessException(409, "只有在站公开的招领可以改题；已有人通过审核的等这单取件结束");
        }

        String question = request.getClaimQuestion() == null ? "" : request.getClaimQuestion().trim();
        String answer = request.getReferenceAnswer() == null ? "" : request.getReferenceAnswer().trim();
        if (question.isEmpty() || answer.isEmpty()) {
            throw new BusinessException(400, "防伪问题和参考答案都要填，缺一个失主就没法自证");
        }

        // 换题前先看有没有人正在答旧题：有的话改题等于偷偷换考题，
        // 已提交的答案也失去比对基准，还会让先答的人吃暗亏。
        Long pending = claimApplyMapper.selectCount(new LambdaQueryWrapper<ClaimApply>()
                .eq(ClaimApply::getItemId, itemId)
                .eq(ClaimApply::getApplyStatus, ClaimStatus.PENDING.getCode()));
        if (pending != null && pending > 0) {
            throw new BusinessException(409, "这件还有 " + pending + " 条待审申请，先审完再改题");
        }

        item.setClaimQuestion(question);
        item.setReferenceAnswer(answer);
        foundItemMapper.updateById(item);
        log.info("改题：itemId={}, pointId={}, operator={}", itemId, dropPointId, operatorId);
    }

    @Override
    public List<InventoryItemVO> listItemsWithoutAnswer(Long dropPointId, Long operatorId) {
        assertPointOperator(dropPointId, operatorId);

        // 只捞在站的两类：6 待入库、1 公开。其它状态补题没有意义（已领取的不再答题）
        List<FoundItem> items = foundItemMapper.selectList(new LambdaQueryWrapper<FoundItem>()
                .eq(FoundItem::getDropPointId, dropPointId)
                .in(FoundItem::getItemStatus,
                        ItemStatus.PENDING_PLACEMENT.getCode(),
                        ItemStatus.PUBLIC.getCode())
                .orderByAsc(FoundItem::getItemStatus)
                .orderByDesc(FoundItem::getPublishedAt));
        List<FoundItem> missing = items.stream()
                .filter(i -> isBlank(i.getClaimQuestion()) || isBlank(i.getReferenceAnswer()))
                .toList();
        if (missing.isEmpty()) {
            return List.of();
        }

        List<Long> itemIds = missing.stream().map(FoundItem::getId).toList();
        Map<Long, HandInLog> logMap = handInLogMapper.selectList(new LambdaQueryWrapper<HandInLog>()
                        .in(HandInLog::getItemId, itemIds)).stream()
                .collect(Collectors.toMap(HandInLog::getItemId, l -> l, (a, b) -> a));
        List<Long> founderIds = missing.stream()
                .map(i -> i.getActualFounderId() != null ? i.getActualFounderId() : i.getFounderId())
                .filter(Objects::nonNull).distinct().toList();
        Map<Long, String> founderNames = founderIds.isEmpty() ? Map.of()
                : userMapper.selectBatchIds(founderIds).stream()
                        .collect(Collectors.toMap(User::getId,
                                u -> u.getRealName() == null ? "" : u.getRealName(), (a, b) -> a));

        return missing.stream().map(i -> {
            InventoryItemVO vo = new InventoryItemVO();
            vo.setItem(i);
            HandInLog hl = logMap.get(i.getId());
            vo.setHandInStatus(hl == null ? 0 : hl.getHandInStatus());
            if (hl != null) {
                vo.setHandInAt(hl.getHandedInAt());
                vo.setCheckedAt(hl.getCheckedAt());
                vo.setCheckNote(hl.getCheckNote());
                vo.setCreditIssued(hl.getCreditIssued());
            }
            Long fid = i.getActualFounderId() != null ? i.getActualFounderId() : i.getFounderId();
            vo.setFounderName(founderNames.get(fid));
            return vo;
        }).collect(Collectors.toList());
    }

    @Override
    @Transactional
    public Map<String, Object> batchUpdateQuestions(Long dropPointId, BatchQuestionRequest request,
                                                    Long operatorId) {
        getDropPointOrThrow(dropPointId);
        assertPointOperator(dropPointId, operatorId);

        List<BatchQuestionRequest.Row> rows = request == null || request.getItems() == null
                ? List.of() : request.getItems();
        if (rows.isEmpty()) {
            throw new BusinessException(400, "没有要补题的物品");
        }
        if (rows.size() > 50) {
            throw new BusinessException(400, "一次最多补 50 件，多了容易点错");
        }

        int updated = 0;
        List<Map<String, Object>> failures = new java.util.ArrayList<>();
        for (BatchQuestionRequest.Row row : rows) {
            String reason = null;
            FoundItem item = row.getItemId() == null ? null : foundItemMapper.selectById(row.getItemId());
            if (row.getItemId() == null) {
                reason = "缺少物品ID";
            } else if (item == null) {
                reason = "物品不存在";
            } else if (!dropPointId.equals(item.getDropPointId())) {
                reason = "物品不属于本站点";
            } else if (!item.getItemStatus().equals(ItemStatus.PENDING_PLACEMENT.getCode())
                    && !item.getItemStatus().equals(ItemStatus.PUBLIC.getCode())) {
                reason = "当前状态不需要补题（只有待入库/在站公开可补）";
            } else if (isBlank(row.getClaimQuestion()) || isBlank(row.getReferenceAnswer())) {
                reason = "问题或答案为空";
            } else if (row.getClaimQuestion().trim().length() > 500) {
                reason = "问题超过 500 字";
            } else if (row.getReferenceAnswer().trim().length() > 5000) {
                reason = "参考答案超过 5000 字";
            } else if (item.getItemStatus().equals(ItemStatus.PUBLIC.getCode())
                    && claimApplyMapper.selectCount(new LambdaQueryWrapper<ClaimApply>()
                    .eq(ClaimApply::getItemId, item.getId())
                    .eq(ClaimApply::getApplyStatus, ClaimStatus.PENDING.getCode())) > 0) {
                reason = "还有待审申请，先审完再补题";
            }

            if (reason == null) {
                item.setClaimQuestion(row.getClaimQuestion().trim());
                item.setReferenceAnswer(row.getReferenceAnswer().trim());
                foundItemMapper.updateById(item);
                updated++;
            } else {
                Map<String, Object> f = new java.util.HashMap<>();
                f.put("itemId", row.getItemId());
                f.put("reason", reason);
                failures.add(f);
            }
        }

        Map<String, Object> result = new java.util.HashMap<>();
        result.put("updated", updated);
        result.put("failed", failures.size());
        result.put("failures", failures);
        log.info("批量补题：pointId={}, updated={}, failed={}, operator={}",
                dropPointId, updated, failures.size(), operatorId);
        return result;
    }

    @Override
    @Transactional
    public Map<String, Object> transferItems(Long fromPointId, Long toPointId, String reason, Long operatorId) {
        DropPoint from = getDropPointOrThrow(fromPointId);
        DropPoint to = getDropPointOrThrow(toPointId);
        if (fromPointId.equals(toPointId)) {
            throw new BusinessException(400, "源站点和目标站点不能是同一个");
        }
        // 移交是「整站搬东西」，只允许源站点负责人本人或系统管理员发起
        assertPointOperator(fromPointId, operatorId);

        // 只搬还在站里的：6 待入库 / 1 公开 / 7 待归还。
        // 认领中(2)、已领取(3)、归档(4)、超期(5)、丢失(8)、作废(0) 一律不搬 ——
        // 这些要么有人正在走流程，要么已经结案，搬走会把别人的单子弄断。
        List<FoundItem> items = foundItemMapper.selectList(new LambdaQueryWrapper<FoundItem>()
                .eq(FoundItem::getDropPointId, fromPointId)
                .in(FoundItem::getItemStatus,
                        ItemStatus.PENDING_PLACEMENT.getCode(),
                        ItemStatus.PUBLIC.getCode(),
                        ItemStatus.RETURNING.getCode())
                .orderByAsc(FoundItem::getId));
        if (items.isEmpty()) {
            throw new BusinessException(409, "源站点没有可移交的在库物品");
        }

        String note = isBlank(reason) ? "站点合并/移交" : reason.trim();
        List<Map<String, Object>> moved = new java.util.ArrayList<>();
        for (FoundItem item : items) {
            item.setDropPointId(toPointId);
            foundItemMapper.updateById(item);

            // 送交记录跟着走：hand_in_log.drop_point_id 记的是「东西现在在哪个站」
            HandInLog handInLog = handInLogMapper.selectOne(new LambdaQueryWrapper<HandInLog>()
                    .eq(HandInLog::getItemId, item.getId()));
            if (handInLog != null) {
                handInLog.setDropPointId(toPointId);
                handInLogMapper.updateById(handInLog);
            }

            // 拾获者要知道东西换地方了，否则照老站点去问会跑空
            Long founderId = item.getActualFounderId() != null ? item.getActualFounderId() : item.getFounderId();
            if (founderId != null && !founderId.equals(operatorId)) {
                messageService.push(founderId, "你的招领物品已转到其他站点",
                        "你送交的「" + item.getTitle() + "」已从「" + from.getName() + "」移交到「"
                                + to.getName() + "」（" + note + "）。后续认领与取件都在新站点办理。",
                        "POINT_TRANSFER", item.getId(), null);
            }

            Map<String, Object> row = new java.util.HashMap<>();
            row.put("itemId", item.getId());
            row.put("title", item.getTitle());
            moved.add(row);
        }

        // 接收站点要提前知道「今天会多出 N 件」，不然盘库对不上
        if (to.getAdminId() != null) {
            messageService.push(to.getAdminId(), "有 " + items.size() + " 件物品转入你负责的站点",
                    "「" + from.getName() + "」移交了 " + items.size() + " 件在库物品过来（" + note
                            + "）。请在工作台核对实物与清单是否一致。",
                    "POINT_TRANSFER", null, null);
        }

        log.info("点位移交：from={}, to={}, items={}, operator={}, reason={}",
                fromPointId, toPointId, items.size(), operatorId, note);

        Map<String, Object> result = new java.util.HashMap<>();
        result.put("count", items.size());
        result.put("items", moved);
        result.put("transferredAt", LocalDateTime.now());
        return result;
    }

    private boolean isBlank(String s) {
        return s == null || s.trim().isEmpty();
    }

    /** 每周最多公开 3 条：统计真正进过公开池的物品（含作废，防「入库→作废→再发」绕额度） */
    private void checkPublicQuota(Long founderId) {
        long publishedThisWeek = foundItemMapper.selectCount(new LambdaQueryWrapper<FoundItem>()
                .eq(FoundItem::getFounderId, founderId)
                .in(FoundItem::getItemStatus,
                        ItemStatus.PUBLIC.getCode(),
                        ItemStatus.CLAIMING.getCode(),
                        ItemStatus.PICKED_UP.getCode(),
                        ItemStatus.RETURNING.getCode(),
                        ItemStatus.EXPIRED.getCode(),
                        ItemStatus.VOIDED.getCode())
                .ge(FoundItem::getPublishedAt, LocalDateTime.now().minus(7, java.time.temporal.ChronoUnit.DAYS)));
        if (publishedThisWeek >= 3) {
            throw new BusinessException(429, "该拾获者本周已公开 3 条招领，额度已满，下周再入库");
        }
    }

    private void validateAdmin(Long adminId) {
        if (adminId == null) {
            return;
        }
        User admin = userMapper.selectById(adminId);
        if (admin == null) {
            throw new BusinessException(404, "指定的管理员不存在");
        }
        if (admin.getRole() != com.school.lostfound.enums.UserRole.POINT_ADMIN
                && admin.getRole() != com.school.lostfound.enums.UserRole.SYS_ADMIN) {
            throw new BusinessException(400, "指定的用户不是站点管理员");
        }
    }

    private void copyRequest(DropPointRequest request, DropPoint dropPoint) {
        dropPoint.setName(request.getName());
        dropPoint.setLocation(request.getLocation());
        dropPoint.setAdminId(request.getAdminId());
        dropPoint.setHasCamera(request.getHasCamera() != null ? request.getHasCamera() : 0);
        dropPoint.setCameraInfo(request.getCameraInfo());
    }

    /**
     * 点位数据只能由该点位负责人或系统管理员碰：跨点位一律 403。
     * 之前只校验「物品属于该点位」，没校验「你是不是这个点位的负责人」，
     * 导致任何点位管理员都能拿别的点位 id 去核销、找回、甚至确认丢失。
     */
    private void assertPointOperator(Long dropPointId, Long operatorId) {
        User operator = operatorId == null ? null : userMapper.selectById(operatorId);
        if (operator == null) {
            throw new BusinessException(403, "权限不足");
        }
        if (operator.getRole() == com.school.lostfound.enums.UserRole.SYS_ADMIN) {
            return;
        }
        DropPoint point = getDropPointOrThrow(dropPointId);
        if (!operatorId.equals(point.getAdminId())) {
            throw new BusinessException(403, "只能操作自己负责的站点");
        }
    }

    private DropPoint getDropPointOrThrow(Long id) {
        DropPoint dropPoint = dropPointMapper.selectById(id);
        if (dropPoint == null) {
            throw new BusinessException(404, "站点不存在");
        }
        return dropPoint;
    }
}
