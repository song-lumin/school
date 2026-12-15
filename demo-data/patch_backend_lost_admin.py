# -*- coding: utf-8 -*-
"""后端：丢失管理（未找回 / 已找回）"""
import io, os

ROOT = r"D:\codex\codex-data\schoollose\backend\src\main\java\com\school\lostfound"


def patch(path, pairs):
    full = os.path.join(ROOT, path)
    raw = io.open(full, encoding='utf-8', newline='').read()
    crlf = '\r\n' in raw
    txt = raw.replace('\r\n', '\n')
    for old, new in pairs:
        assert txt.count(old) == 1, '%s: anchor count=%d -> %s' % (path, txt.count(old), old[:60])
        txt = txt.replace(old, new)
    io.open(full, 'w', encoding='utf-8', newline='').write(txt.replace('\n', '\r\n') if crlf else txt)
    print('patched', path)


# 1) 实体：两个时间点
patch(r"entity\FoundItem.java", [(
    """    private Integer expireWarningSent;
""",
    """    private Integer expireWarningSent;

    /** 被判为「丢失待查」的时间：进丢失管理的起点 */
    private LocalDateTime lostAt;

    /** 找回时间：非空即「已找回」，与物品当前状态无关（可能已重新公开或又被领取） */
    private LocalDateTime lostRecoveredAt;
""")])

# 2) 判为丢失的两处都打时间戳
patch(r"service\impl\DisputeServiceImpl.java", [
    (
        """                case "LOST" -> item.setItemStatus(ItemStatus.LOST.getCode());""",
        """                case "LOST" -> {
                    item.setItemStatus(ItemStatus.LOST.getCode());
                    if (item.getLostAt() == null) {
                        item.setLostAt(LocalDateTime.now());
                    }
                }"""),
    (
        """            boolean alreadyLost = item.getItemStatus() != null && item.getItemStatus().equals(ItemStatus.LOST.getCode());
            item.setItemStatus(ItemStatus.LOST.getCode());
            foundItemMapper.updateById(item);""",
        """            boolean alreadyLost = item.getItemStatus() != null && item.getItemStatus().equals(ItemStatus.LOST.getCode());
            item.setItemStatus(ItemStatus.LOST.getCode());
            if (item.getLostAt() == null) {
                // 进丢失管理的起点；结案会再走一遍本分支，不能把时间往后推
                item.setLostAt(LocalDateTime.now());
            }
            foundItemMapper.updateById(item);""")])

# 3) 找回时记时间
patch(r"service\impl\DropPointServiceImpl.java", [
    (
        """                .set(FoundItem::getPublishedAt, LocalDateTime.now())
                .set(FoundItem::getExpireWarningSent, 0);""",
        """                .set(FoundItem::getPublishedAt, LocalDateTime.now())
                .set(FoundItem::getLostRecoveredAt, LocalDateTime.now())
                .set(FoundItem::getExpireWarningSent, 0);"""),
    (
        """    @Override
    public List<InventoryItemVO> getInventory(Long dropPointId) {""",
        """    @Override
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

        String st = state == null || state.isBlank() ? "all" : state.trim().toLowerCase();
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
            Long founderId = item.getActualFounderId() != null ? item.getActualFounderId() : item.getFounderId();
            vo.setFounderName(userNames.get(founderId));
            Dispute d = lastDispute.get(item.getId());
            if (d != null) {
                vo.setDisputeId(d.getId());
                vo.setDisputeStatus(d.getStatus());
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
    public List<InventoryItemVO> getInventory(Long dropPointId) {"""),
    (
        """import com.school.lostfound.vo.InventoryItemVO;""",
        """import com.school.lostfound.vo.InventoryItemVO;
import com.school.lostfound.vo.LostItemVO;""")])

# 4) 接口声明
patch(r"service\DropPointService.java", [(
    """    List<InventoryItemVO> getInventory(Long dropPointId);""",
    """    /** 丢失管理清单：state = all / pending(未找回) / recovered(已找回) / closed(已确认丢失归档) */
    List<LostItemVO> listLostItems(String state, Long operatorId);

    List<InventoryItemVO> getInventory(Long dropPointId);""")])

# 5) 控制器端点（放在 /{id}/inventory 之前，避免与 /{id} 抢路径）
patch(r"controller\DropPointController.java", [
    (
        """    @GetMapping("/{id}/inventory")""",
        """    @GetMapping("/lost/list")
    @PreAuthorize("hasAnyRole('POINT_ADMIN', 'SYS_ADMIN')")
    public Result<List<LostItemVO>> lostItems(@RequestParam(required = false) String state,
                                              Authentication authentication) {
        Long userId = (Long) authentication.getPrincipal();
        return Result.success(dropPointService.listLostItems(state, userId));
    }

    @GetMapping("/{id}/inventory")"""),
    (
        """import com.school.lostfound.vo.InventoryItemVO;""",
        """import com.school.lostfound.vo.InventoryItemVO;
import com.school.lostfound.vo.LostItemVO;""")])

# 6) 新 VO
vo = os.path.join(ROOT, r"vo\LostItemVO.java")
if os.path.exists(vo):
    print('VO already exists')
else:
    io.open(vo, 'w', encoding='utf-8', newline='').write('''package com.school.lostfound.vo;

import lombok.Data;

import java.time.LocalDateTime;

/** 丢失管理一条记录：物品被判为「丢失待查」之后的所有情况 */
@Data
public class LostItemVO {
    private Long id;
    private String title;
    private String category;
    private String coverImage;
    private Integer itemStatus;
    private Long pointId;
    private String pointName;
    private LocalDateTime lostAt;
    private LocalDateTime lostRecoveredAt;
    private LocalDateTime takedownAt;
    private String takedownReason;
    private Long disputeId;
    private Integer disputeStatus;
    private String founderName;
}
'''.replace('\n', '\r\n'))
    print('created vo/LostItemVO.java')
print('DONE')
