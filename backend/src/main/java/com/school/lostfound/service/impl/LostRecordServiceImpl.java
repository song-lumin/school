package com.school.lostfound.service.impl;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.baomidou.mybatisplus.core.conditions.update.LambdaUpdateWrapper;
import com.school.lostfound.dto.LostRecordUpdateRequest;
import com.school.lostfound.entity.*;
import com.school.lostfound.enums.ClaimStatus;
import com.school.lostfound.enums.ItemStatus;
import com.school.lostfound.enums.UserRole;
import com.school.lostfound.exception.BusinessException;
import com.school.lostfound.mapper.*;
import com.school.lostfound.service.LostRecordService;
import com.school.lostfound.service.MessageService;
import com.school.lostfound.vo.LostRecordVO;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.*;

/**
 * 丢失档案实现。
 * 口径：
 * 1) 一件物品只有一份档案，判丢时开档，重复调用不新建；
 * 2) 失主优先取「被『物品丢失』终止的那条申请」的认领人，其次取已完成的申请人；
 * 3) 联系方式统一走平台站内信（PLATFORM），系统不额外收集手机号；
 * 4) 档案只记事实与轨迹，不参与积分计算。
 */
@Slf4j
@Service
@RequiredArgsConstructor
public class LostRecordServiceImpl implements LostRecordService {

    private static final DateTimeFormatter FMT = DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm");

    private final LostRecordMapper lostRecordMapper;
    private final FoundItemMapper foundItemMapper;
    private final DropPointMapper dropPointMapper;
    private final UserMapper userMapper;
    private final ClaimApplyMapper claimApplyMapper;
    private final DisputeMapper disputeMapper;
    private final SiteLiabilityMapper siteLiabilityMapper;
    private final MessageService messageService;

    // ---------------------------------------------------------------- 开档与回写

    @Override
    @Transactional
    public void open(FoundItem item, String source, Long operatorId, String reason) {
        if (item == null || item.getId() == null) {
            return;
        }
        LostRecord exists = findByItem(item.getId());
        if (exists != null) {
            return;
        }
        LocalDateTime now = LocalDateTime.now();
        LostRecord record = new LostRecord();
        record.setItemId(item.getId());
        record.setDropPointId(item.getDropPointId());
        record.setLostAt(item.getLostAt() == null ? now : item.getLostAt());
        record.setLostBy(operatorId);
        record.setLostSource(source == null ? "POINT" : source);
        record.setLostReason(reason);
        record.setContactChannel("PLATFORM");
        record.setNotifyCount(0);

        Long ownerId = inferOwner(item.getId());
        if (ownerId != null) {
            record.setOwnerUserId(ownerId);
            record.setOwnerName(realNameOf(ownerId));
        }
        lostRecordMapper.insert(record);

        // 失主已知：判丢当场通知一次，说明「东西现在在哪、下一步等什么」
        if (ownerId != null) {
            pushOwner(record, item, "物品被判丢失 · 档案已建立",
                    "你认领的「" + item.getTitle() + "」在" + pointName(record.getDropPointId())
                            + "被判为丢失（" + record.getLostAt().format(FMT) + "）。"
                            + "已建立丢失档案，站点会继续查找；找到后会再通知你线下取回，不需要重新提交认领。");
        }
        log.info("丢失档案开档：itemId={}, source={}, owner={}, operator={}",
                item.getId(), record.getLostSource(), ownerId, operatorId);
    }

    @Override
    @Transactional
    public void onRecovered(Long itemId, Long operatorId) {
        LostRecord record = ensure(itemId);
        if (record == null || record.getRecoveredAt() != null) {
            return;
        }
        LocalDateTime now = LocalDateTime.now();
        lostRecordMapper.update(null, new LambdaUpdateWrapper<LostRecord>()
                .eq(LostRecord::getId, record.getId())
                .set(LostRecord::getRecoveredAt, now)
                .set(LostRecord::getRecoveredBy, operatorId));
        log.info("丢失档案记录找回：itemId={}, operator={}", itemId, operatorId);
    }

    @Override
    @Transactional
    public void onTaken(Long itemId, Long operatorId, Long takerUserId, String takerName, String handoverNote) {
        LostRecord record = ensure(itemId);
        if (record == null) {
            return;
        }
        LocalDateTime now = LocalDateTime.now();
        String name = takerName;
        if ((name == null || name.isBlank()) && takerUserId != null) {
            name = realNameOf(takerUserId);
        }
        lostRecordMapper.update(null, new LambdaUpdateWrapper<LostRecord>()
                .eq(LostRecord::getId, record.getId())
                .set(LostRecord::getTakenAt, now)
                .set(LostRecord::getTakenBy, operatorId)
                .set(LostRecord::getTakerUserId, takerUserId)
                .set(LostRecord::getTakerName, name)
                .set(LostRecord::getHandoverNote, handoverNote)
                .set(LostRecord::getCloseType, "TAKEN")
                .set(LostRecord::getClosedAt, now)
                .set(LostRecord::getCloseNote, "已交付失主，档案结案"));
        log.info("丢失档案记录取走：itemId={}, taker={}, operator={}", itemId, takerUserId, operatorId);
    }

    @Override
    @Transactional
    public void onClosed(Long itemId, Long operatorId, String closeType, String note) {
        LostRecord record = ensure(itemId);
        if (record == null) {
            return;
        }
        // 已经交付失主的档案不再被「自动归档」覆盖结论
        if ("TAKEN".equals(record.getCloseType()) && "TAKEN".equals(closeType)) {
            return;
        }
        lostRecordMapper.update(null, new LambdaUpdateWrapper<LostRecord>()
                .eq(LostRecord::getId, record.getId())
                .set(LostRecord::getCloseType, closeType)
                .set(LostRecord::getClosedAt, LocalDateTime.now())
                .set(LostRecord::getCloseNote, note));
        log.info("丢失档案结案：itemId={}, closeType={}, operator={}", itemId, closeType, operatorId);
    }

    // ---------------------------------------------------------------- 读取与编辑

    @Override
    public LostRecordVO getArchive(Long itemId, Long operatorId) {
        FoundItem item = loadItem(itemId);
        assertVisible(item, operatorId);
        LostRecord record = ensure(itemId);
        if (record == null) {
            throw new BusinessException(404, "这件物品没有丢失档案");
        }
        return toVO(item, record);
    }

    @Override
    @Transactional
    public LostRecordVO updateArchive(Long itemId, LostRecordUpdateRequest request, Long operatorId) {
        FoundItem item = loadItem(itemId);
        assertVisible(item, operatorId);
        LostRecord record = ensure(itemId);
        if (record == null) {
            throw new BusinessException(404, "这件物品没有丢失档案");
        }
        Long ownerId = request.getOwnerUserId();
        if (ownerId != null && ownerId > 0) {
            User owner = userMapper.selectById(ownerId);
            if (owner == null) {
                throw new BusinessException(400, "失主账号不存在");
            }
            record.setOwnerUserId(ownerId);
            record.setOwnerName(request.getOwnerName() == null || request.getOwnerName().isBlank()
                    ? owner.getRealName() : request.getOwnerName().trim());
        } else if (ownerId != null) {
            record.setOwnerUserId(null);
            record.setOwnerName(request.getOwnerName());
        } else if (request.getOwnerName() != null) {
            record.setOwnerName(request.getOwnerName().trim());
        }

        // 电话：现场直接登记，空串视为清空
        if (request.getOwnerPhone() != null) {
            String phone = request.getOwnerPhone().replace(" ", "").trim();
            record.setOwnerPhone(phone.isEmpty() ? null : phone);
        }

        // 渠道自动推导：有平台账号 → 站内信；只有电话 → 电话约到站；都没有 → 暂不联系。
        // 不再让管理员手选，避免「选了站内信但档案里根本没有账号」这种死状态。
        String channel = request.getContactChannel();
        if (channel != null && !channel.isBlank()) {
            String c = channel.trim().toUpperCase();
            if (!List.of("PLATFORM", "OFFLINE", "NONE").contains(c)) {
                throw new BusinessException(400, "联系方式只能是 PLATFORM / OFFLINE / NONE");
            }
            record.setContactChannel(c);
        } else {
            record.setContactChannel(record.getOwnerUserId() != null ? "PLATFORM"
                    : record.getOwnerPhone() != null ? "OFFLINE" : "NONE");
        }
        if (request.getOwnerNote() != null) {
            record.setOwnerNote(request.getOwnerNote().trim());
        }
        // 显式 set：updateById 默认跳过 null，清空账号或电话时会留下旧值
        lostRecordMapper.update(null, new LambdaUpdateWrapper<LostRecord>()
                .eq(LostRecord::getId, record.getId())
                .set(LostRecord::getOwnerUserId, record.getOwnerUserId())
                .set(LostRecord::getOwnerName, record.getOwnerName())
                .set(LostRecord::getOwnerPhone, record.getOwnerPhone())
                .set(LostRecord::getContactChannel, record.getContactChannel())
                .set(LostRecord::getOwnerNote, record.getOwnerNote())
                .set(LostRecord::getUpdatedAt, LocalDateTime.now()));
        log.info("丢失档案补录：itemId={}, owner={}, channel={}, operator={}",
                itemId, record.getOwnerUserId(), record.getContactChannel(), operatorId);
        return toVO(item, lostRecordMapper.selectById(record.getId()));
    }

    @Override
    @Transactional
    public LostRecordVO notifyOwner(Long itemId, Long operatorId) {
        FoundItem item = loadItem(itemId);
        assertVisible(item, operatorId);
        LostRecord record = ensure(itemId);
        if (record == null) {
            throw new BusinessException(404, "这件物品没有丢失档案");
        }
        if (record.getOwnerUserId() == null) {
            // 没有平台账号：有电话就让他打电话，没电话就让他先登记
            throw new BusinessException(400, record.getOwnerPhone() != null
                    ? "档案里只有电话（" + record.getOwnerPhone() + "），平台推不了站内信，请直接打电话或当面告知"
                    : "档案里还没有失主，先在「失主」一栏填姓名与联系电话");
        }
        if ("NONE".equals(record.getContactChannel())) {
            throw new BusinessException(409, "这份档案的失主还没登记平台账号和电话，先在档案里补上再通知");
        }
        String stage = record.getTakenAt() != null ? "已取走"
                : record.getRecoveredAt() != null ? "已找回，等你来取"
                : "仍在查找中";
        pushOwner(record, item, "丢失件进展 · " + item.getTitle(),
                "「" + item.getTitle() + "」当前状态：" + stage + "。判丢时间 "
                        + (record.getLostAt() == null ? "—" : record.getLostAt().format(FMT))
                        + "，保管站点：" + pointName(record.getDropPointId())
                        + "。如有疑问可直接回复站点，或到站点现场核对。");
        return toVO(item, lostRecordMapper.selectById(record.getId()));
    }

    @Override
    public List<Map<String, Object>> searchOwners(String keyword, Long operatorId) {
        User operator = userMapper.selectById(operatorId);
        if (operator == null || (operator.getRole() != UserRole.SYS_ADMIN
                && operator.getRole() != UserRole.POINT_ADMIN)) {
            throw new BusinessException(403, "只有点位负责人或系统管理员可以补录失主");
        }
        if (keyword == null || keyword.isBlank()) {
            return List.of();
        }
        String k = keyword.trim();
        List<User> users = userMapper.selectList(new LambdaQueryWrapper<User>()
                .and(w -> w.like(User::getUsername, k).or().like(User::getRealName, k))
                .last("LIMIT 10"));
        List<Map<String, Object>> out = new ArrayList<>();
        for (User u : users) {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("id", u.getId());
            m.put("username", u.getUsername());
            m.put("realName", u.getRealName());
            m.put("role", u.getRole() == null ? null : u.getRole().name());
            out.add(m);
        }
        return out;
    }

    // ---------------------------------------------------------------- 失主自助

    @Override
    @Transactional
    public LostRecordVO updateSelf(Long itemId, com.school.lostfound.dto.LostSelfRequest request, Long userId) {
        FoundItem item = loadItem(itemId);
        LostRecord record = ensure(itemId);
        if (record == null) {
            throw new BusinessException(404, "这件物品还没有丢失档案，先联系站点确认丢失");
        }
        if (record.getOwnerUserId() == null || !record.getOwnerUserId().equals(userId)) {
            throw new BusinessException(403, "这份档案登记的失主不是你，先让站点在档案里把你补成失主");
        }
        if (request.getSelfLostAt() != null) {
            record.setSelfLostAt(request.getSelfLostAt());
        }
        if (request.getSelfLostPlace() != null) {
            record.setSelfLostPlace(request.getSelfLostPlace().trim());
        }
        if (request.getSelfLostDesc() != null) {
            record.setSelfLostDesc(request.getSelfLostDesc().trim());
        }
        record.setSelfSubmittedAt(LocalDateTime.now());
        lostRecordMapper.updateById(record);

        // 站点侧要知道失主补了话，否则这份自述没人看
        Long adminId = pointAdminIdOf(record.getDropPointId());
        if (adminId != null && !adminId.equals(userId)) {
            messageService.push(adminId, "失主补充了丢失经过 · " + item.getTitle(),
                    realNameOf(userId) + " 在自己的「我的丢失」里补了这件物品的丢失信息（"
                            + (record.getSelfLostAt() == null ? "时间未填"
                            : record.getSelfLostAt().format(FMT))
                            + " / " + (record.getSelfLostPlace() == null || record.getSelfLostPlace().isBlank()
                            ? "地点未填" : record.getSelfLostPlace())
                            + "）。可在丢失档案里查看，并直接和他沟通。",
                    "LOST_RECORD", itemId, null);
        }
        log.info("失主自助补录：itemId={}, user={}", itemId, userId);
        return toVO(item, lostRecordMapper.selectById(record.getId()));
    }

    @Override
    public List<LostRecordVO> myLost(Long userId) {
        List<LostRecord> records = lostRecordMapper.selectList(new LambdaQueryWrapper<LostRecord>()
                .eq(LostRecord::getOwnerUserId, userId)
                .orderByDesc(LostRecord::getLostAt).orderByDesc(LostRecord::getId)
                .last("LIMIT 100"));
        List<LostRecordVO> out = new ArrayList<>();
        for (LostRecord r : records) {
            FoundItem item = foundItemMapper.selectById(r.getItemId());
            if (item == null) {
                continue;
            }
            out.add(toVO(item, r));
        }
        return out;
    }

    private Long pointAdminIdOf(Long pointId) {
        if (pointId == null) {
            return null;
        }
        DropPoint point = dropPointMapper.selectById(pointId);
        return point == null ? null : point.getAdminId();
    }

    // ---------------------------------------------------------------- 内部工具

    private LostRecord findByItem(Long itemId) {
        return lostRecordMapper.selectOne(new LambdaQueryWrapper<LostRecord>()
                .eq(LostRecord::getItemId, itemId).last("LIMIT 1"));
    }

    /** 取档案；万一历史数据没回填，按 found_item 的 lost_at 现场补一份 */
    private LostRecord ensure(Long itemId) {
        LostRecord record = findByItem(itemId);
        if (record != null) {
            return record;
        }
        FoundItem item = foundItemMapper.selectById(itemId);
        if (item == null || item.getLostAt() == null) {
            return null;
        }
        open(item, "BACKFILL", null, "历史丢件自动补档");
        return findByItem(itemId);
    }

    /** 失主推断：优先「被物品丢失终止」的申请，其次已完成的申请 */
    private Long inferOwner(Long itemId) {
        ClaimApply terminated = claimApplyMapper.selectOne(new LambdaQueryWrapper<ClaimApply>()
                .eq(ClaimApply::getItemId, itemId)
                .eq(ClaimApply::getApplyStatus, ClaimStatus.REJECTED.getCode())
                .like(ClaimApply::getRejectReason, "物品丢失")
                .orderByDesc(ClaimApply::getId).last("LIMIT 1"));
        if (terminated != null && terminated.getClaimerId() != null) {
            return terminated.getClaimerId();
        }
        ClaimApply completed = claimApplyMapper.selectOne(new LambdaQueryWrapper<ClaimApply>()
                .eq(ClaimApply::getItemId, itemId)
                .eq(ClaimApply::getApplyStatus, ClaimStatus.COMPLETED.getCode())
                .orderByDesc(ClaimApply::getId).last("LIMIT 1"));
        return completed == null ? null : completed.getClaimerId();
    }

    private void pushOwner(LostRecord record, FoundItem item, String title, String content) {
        if (record.getOwnerUserId() == null) {
            return;
        }
        messageService.push(record.getOwnerUserId(), title, content, "LOST_RECORD", item.getId(), null);
        LocalDateTime now = LocalDateTime.now();
        lostRecordMapper.update(null, new LambdaUpdateWrapper<LostRecord>()
                .eq(LostRecord::getId, record.getId())
                .set(LostRecord::getNotifyCount,
                        (record.getNotifyCount() == null ? 0 : record.getNotifyCount()) + 1)
                .set(LostRecord::getFirstNotifiedAt,
                        record.getFirstNotifiedAt() == null ? now : record.getFirstNotifiedAt())
                .set(LostRecord::getLastNotifiedAt, now));
    }

    private FoundItem loadItem(Long itemId) {
        FoundItem item = foundItemMapper.selectById(itemId);
        if (item == null) {
            throw new BusinessException(404, "物品不存在");
        }
        return item;
    }

    /** 能看档案的人：系统管理员，或该物品所在点位的负责人 */
    private void assertVisible(FoundItem item, Long operatorId) {
        User operator = userMapper.selectById(operatorId);
        if (operator == null) {
            throw new BusinessException(403, "账号不存在");
        }
        if (operator.getRole() == UserRole.SYS_ADMIN) {
            return;
        }
        DropPoint point = item.getDropPointId() == null ? null : dropPointMapper.selectById(item.getDropPointId());
        if (point == null || point.getAdminId() == null || !point.getAdminId().equals(operatorId)) {
            throw new BusinessException(403, "只能查看自己站点物品的丢失档案");
        }
    }

    private String pointName(Long pointId) {
        if (pointId == null) {
            return "站点";
        }
        DropPoint p = dropPointMapper.selectById(pointId);
        return p == null || p.getName() == null ? "站点" : p.getName();
    }

    private String realNameOf(Long userId) {
        if (userId == null) {
            return null;
        }
        User u = userMapper.selectById(userId);
        if (u == null) {
            return null;
        }
        return u.getRealName() == null || u.getRealName().isBlank() ? u.getUsername() : u.getRealName();
    }

    private String userNameOf(Long userId) {
        if (userId == null) {
            return null;
        }
        User u = userMapper.selectById(userId);
        return u == null ? null : u.getUsername();
    }

    private static String sourceLabel(String source) {
        if (source == null) {
            return "点位判定";
        }
        return switch (source) {
            case "DISPUTE" -> "工单定责判丢";
            case "AUTO" -> "巡检自动判丢";
            case "BACKFILL" -> "历史丢件补档";
            default -> "点位手判";
        };
    }

    private static String channelLabel(String channel) {
        if (channel == null) {
            return "平台站内信";
        }
        return switch (channel) {
            case "OFFLINE" -> "线下当面联系";
            case "NONE" -> "暂不联系";
            default -> "平台站内信";
        };
    }

    private static String closeLabel(String closeType) {
        if (closeType == null) {
            return null;
        }
        return switch (closeType) {
            case "TAKEN" -> "已交付失主";
            case "VOIDED" -> "丢失结论被驳回";
            default -> "确认找不回 · 归档";
        };
    }

    private static String applyStatusLabel(Integer status) {
        if (status == null) {
            return "—";
        }
        return switch (status) {
            case 0 -> "待审核";
            case 1 -> "已完成";
            case 2 -> "已终止";
            case 3 -> "锁定中";
            case 4 -> "通过待取件";
            default -> "状态" + status;
        };
    }

    private LostRecordVO toVO(FoundItem item, LostRecord record) {
        LostRecordVO vo = new LostRecordVO();
        vo.setId(record.getId());
        vo.setItemId(item.getId());
        vo.setTitle(item.getTitle());
        vo.setCategory(item.getCategory());
        vo.setItemStatus(item.getItemStatus());
        if (item.getImages() != null && !item.getImages().isEmpty()) {
            vo.setCoverImage(item.getImages().get(0));
        }
        vo.setPointId(record.getDropPointId());
        vo.setPointName(pointName(record.getDropPointId()));
        Long founderId = item.getActualFounderId() != null ? item.getActualFounderId() : item.getFounderId();
        vo.setFounderName(realNameOf(founderId));

        vo.setLostAt(record.getLostAt());
        vo.setLostBy(record.getLostBy());
        vo.setLostByName(realNameOf(record.getLostBy()));
        vo.setLostSource(record.getLostSource());
        vo.setLostSourceLabel(sourceLabel(record.getLostSource()));
        vo.setLostReason(record.getLostReason());

        vo.setOwnerUserId(record.getOwnerUserId());
        vo.setOwnerUserName(userNameOf(record.getOwnerUserId()));
        vo.setOwnerRealName(realNameOf(record.getOwnerUserId()));
        vo.setOwnerName(record.getOwnerName());
        vo.setOwnerPhone(record.getOwnerPhone());
        vo.setContactChannel(record.getContactChannel());
        vo.setContactChannelLabel(channelLabel(record.getContactChannel()));
        vo.setOwnerNote(record.getOwnerNote());
        vo.setSelfLostAt(record.getSelfLostAt());
        vo.setSelfLostPlace(record.getSelfLostPlace());
        vo.setSelfLostDesc(record.getSelfLostDesc());
        vo.setSelfSubmittedAt(record.getSelfSubmittedAt());
        vo.setNotifyCount(record.getNotifyCount());
        vo.setFirstNotifiedAt(record.getFirstNotifiedAt());
        vo.setLastNotifiedAt(record.getLastNotifiedAt());

        vo.setRecoveredAt(record.getRecoveredAt());
        vo.setRecoveredByName(realNameOf(record.getRecoveredBy()));
        vo.setTakenAt(record.getTakenAt());
        vo.setTakenByName(realNameOf(record.getTakenBy()));
        vo.setTakerUserId(record.getTakerUserId());
        vo.setTakerUserName(userNameOf(record.getTakerUserId()));
        vo.setTakerName(record.getTakerName());
        vo.setHandoverNote(record.getHandoverNote());

        vo.setCloseType(record.getCloseType());
        vo.setCloseTypeLabel(closeLabel(record.getCloseType()));
        vo.setClosedAt(record.getClosedAt());
        vo.setCloseNote(record.getCloseNote());

        // 认领尝试：谁试过、到哪一步、为什么被终止
        Map<Long, String> nameCache = new HashMap<>();
        for (ClaimApply a : claimApplyMapper.selectList(new LambdaQueryWrapper<ClaimApply>()
                .eq(ClaimApply::getItemId, item.getId()).orderByDesc(ClaimApply::getId))) {
            LostRecordVO.Attempt at = new LostRecordVO.Attempt();
            at.setApplyId(a.getId());
            at.setClaimerId(a.getClaimerId());
            String nm = nameCache.computeIfAbsent(a.getClaimerId(), this::realNameOf);
            at.setClaimerName(nm);
            at.setApplyStatus(a.getApplyStatus());
            at.setApplyStatusLabel(applyStatusLabel(a.getApplyStatus()));
            at.setSubmitAt(a.getCreatedAt());
            at.setRejectReason(a.getRejectReason());
            at.setConfidenceScore(a.getConfidenceScore());
            at.setCreditIssued(a.getCreditIssued() != null && a.getCreditIssued() == 1);
            vo.getClaims().add(at);
        }

        Dispute dispute = disputeMapper.selectOne(new LambdaQueryWrapper<Dispute>()
                .eq(Dispute::getItemId, item.getId()).orderByDesc(Dispute::getId).last("LIMIT 1"));
        if (dispute != null) {
            vo.setDisputeId(dispute.getId());
            vo.setDisputeStatus(dispute.getStatus());
            vo.setSiteVerdict(dispute.getSiteVerdict());
        }
        SiteLiability liability = siteLiabilityMapper.selectOne(new LambdaQueryWrapper<SiteLiability>()
                .eq(SiteLiability::getItemId, item.getId()).orderByDesc(SiteLiability::getId).last("LIMIT 1"));
        if (liability != null) {
            vo.setLiabilityId(liability.getId());
            vo.setLiabilityStatus(liability.getStatus());
        }

        // 处置轨迹
        if (record.getLostAt() != null) {
            vo.getTimeline().add(new LostRecordVO.Timeline(record.getLostAt(), "判为丢失",
                    (record.getLostReason() == null || record.getLostReason().isBlank()
                            ? sourceLabel(record.getLostSource()) : record.getLostReason())
                            + (record.getLostBy() == null ? "" : " · 经办：" + realNameOf(record.getLostBy()))));
        }
        if (record.getFirstNotifiedAt() != null) {
            vo.getTimeline().add(new LostRecordVO.Timeline(record.getFirstNotifiedAt(), "通知失主",
                    "第 1 次平台通知" + (record.getNotifyCount() != null && record.getNotifyCount() > 1
                            ? "，累计 " + record.getNotifyCount() + " 次" : "")));
        }
        if (record.getSelfSubmittedAt() != null) {
            vo.getTimeline().add(new LostRecordVO.Timeline(record.getSelfSubmittedAt(), "失主补充经过",
                    "失主自己补了丢失信息（"
                            + (record.getSelfLostAt() == null ? "时间未填" : record.getSelfLostAt().format(FMT))
                            + " / " + (record.getSelfLostPlace() == null || record.getSelfLostPlace().isBlank()
                            ? "地点未填" : record.getSelfLostPlace()) + "）"));
        }
        if (record.getRecoveredAt() != null) {
            vo.getTimeline().add(new LostRecordVO.Timeline(record.getRecoveredAt(), "找回",
                    "实物回到站点" + (record.getRecoveredBy() == null ? ""
                            : " · 经办：" + realNameOf(record.getRecoveredBy())))
            );
        }
        if (record.getTakenAt() != null) {
            vo.getTimeline().add(new LostRecordVO.Timeline(record.getTakenAt(), "交付失主",
                    "取走人：" + (record.getTakerName() == null ? "未登记" : record.getTakerName())
                            + (record.getTakerUserId() == null ? "" : "（" + userNameOf(record.getTakerUserId()) + "）")
                            + (record.getHandoverNote() == null || record.getHandoverNote().isBlank()
                            ? "" : " · " + record.getHandoverNote())
                            + (record.getTakenBy() == null ? "" : " · 经办：" + realNameOf(record.getTakenBy()))));
        }
        if (record.getClosedAt() != null && record.getTakenAt() == null) {
            vo.getTimeline().add(new LostRecordVO.Timeline(record.getClosedAt(), "结案",
                    (closeLabel(record.getCloseType()) == null ? "归档" : closeLabel(record.getCloseType()))
                            + (record.getCloseNote() == null ? "" : " · " + record.getCloseNote())));
        }
        for (LostRecordVO.Attempt at : vo.getClaims()) {
            if (at.getSubmitAt() != null) {
                vo.getTimeline().add(new LostRecordVO.Timeline(at.getSubmitAt(), "认领尝试",
                        (at.getClaimerName() == null ? "用户#" + at.getClaimerId() : at.getClaimerName())
                                + " · " + at.getApplyStatusLabel()
                                + (at.getRejectReason() == null ? "" : " · " + at.getRejectReason())));
            }
        }
        vo.getTimeline().sort(Comparator.comparing(LostRecordVO.Timeline::getAt,
                Comparator.nullsLast(Comparator.naturalOrder())));
        return vo;
    }

    /** 物品状态与档案的一致性提醒用（供前端展示，不做修改） */
    @SuppressWarnings("unused")
    private static boolean isLostNow(Integer itemStatus) {
        return itemStatus != null && itemStatus.equals(ItemStatus.LOST.getCode());
    }
}