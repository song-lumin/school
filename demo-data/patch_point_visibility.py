# -*- coding: utf-8 -*-
"""投放点按权限可见：未认领通过者不返回投放点名称与负责人电话"""
import io

# 1) VO 加标记字段
p_vo = r"D:\codex\codex-data\schoollose\backend\src\main\java\com\school\lostfound\vo\FoundItemVO.java"
raw_vo = io.open(p_vo, encoding='utf-8', newline='').read()
crlf_vo = '\r\n' in raw_vo
s = raw_vo.replace('\r\n', '\n')
old = """    private String dropPointAdminPhone;\n"""
new = """    private String dropPointAdminPhone;\n    /** true = 当前用户看不到具体投放点（未认领通过），前端提示「认领通过后显示」 */\n    private Boolean pointLocked;\n"""
assert s.count(old) == 1
s = s.replace(old, new)
io.open(p_vo, 'w', encoding='utf-8', newline='').write(s.replace('\n', '\r\n') if crlf_vo else s)

# 2) 服务层：注入 ClaimApplyMapper + 权限过滤
p = r"D:\codex\codex-data\schoollose\backend\src\main\java\com\school\lostfound\service\impl\FoundItemServiceImpl.java"
raw = io.open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
t = raw.replace('\r\n', '\n')

# imports
old_imports = """import com.school.lostfound.entity.Dispute;\n"""
new_imports = """import com.school.lostfound.entity.ClaimApply;\nimport com.school.lostfound.entity.Dispute;\n"""
assert t.count(old_imports) == 1
t = t.replace(old_imports, new_imports)

old_imp2 = """import com.school.lostfound.enums.ItemStatus;\n"""
new_imp2 = """import com.school.lostfound.enums.ClaimStatus;\nimport com.school.lostfound.enums.ItemStatus;\n"""
assert t.count(old_imp2) == 1
t = t.replace(old_imp2, new_imp2)

old_imp3 = """import com.school.lostfound.mapper.DropPointMapper;\n"""
new_imp3 = """import com.school.lostfound.mapper.ClaimApplyMapper;\nimport com.school.lostfound.mapper.DropPointMapper;\n"""
assert t.count(old_imp3) == 1
t = t.replace(old_imp3, new_imp3)

old_imp4 = """import org.springframework.stereotype.Service;\n"""
new_imp4 = """import org.springframework.security.core.Authentication;\nimport org.springframework.security.core.context.SecurityContextHolder;\nimport org.springframework.stereotype.Service;\n"""
assert t.count(old_imp4) == 1
t = t.replace(old_imp4, new_imp4)

# 注入 mapper
old_dep = """    private final LostNoticeMapper lostNoticeMapper;\n"""
new_dep = """    private final LostNoticeMapper lostNoticeMapper;\n    private final ClaimApplyMapper claimApplyMapper;\n"""
assert t.count(old_dep) == 1
t = t.replace(old_dep, new_dep)

# 替换 map 段
old_map = """        return items.stream()
                .map(item -> {
                    FoundItemVO vo = FoundItemVO.fromEntity(
                            item,
                            founderNames.get(item.getFounderId()),
                            dropPointNames.get(item.getDropPointId()),
                            isNewUser(foundersById.get(item.getFounderId()), item));
                    Long adminId = pointAdminIdByPoint.get(item.getDropPointId());
                    User admin = adminId == null ? null : pointAdmins.get(adminId);
                    if (admin != null) {
                        vo.setDropPointAdminName(admin.getRealName());
                        vo.setDropPointAdminPhone(admin.getPhone());
                    }
                    return vo;
                })
                .collect(Collectors.toList());
"""
assert t.count(old_map) == 1

new_map = """        // 投放点只向「物品发布人 / 管辖该点位的站点负责人 / 系统管理员 / 认领已通过的本人物主」展示，
        // 其余用户（含未登录、认领待审核、已被拒）一律拿不到点位名与负责人电话
        Authentication auth = SecurityContextHolder.getContext().getAuthentication();
        final Long currentUserId = (auth != null && auth.getPrincipal() instanceof Long uid) ? uid : null;
        final boolean isSystemAdmin = auth != null && auth.getAuthorities().stream()
                .anyMatch(a -> "ROLE_SYS_ADMIN".equals(a.getAuthority()));

        java.util.Set<Long> approvedItemIds = new java.util.HashSet<>();
        if (currentUserId != null) {
            List<Long> itemIds = items.stream().map(FoundItem::getId).filter(Objects::nonNull).toList();
            if (!itemIds.isEmpty()) {
                List<ClaimApply> mine = claimApplyMapper.selectList(new LambdaQueryWrapper<ClaimApply>()
                        .eq(ClaimApply::getClaimerId, currentUserId)
                        .in(ClaimApply::getItemId, itemIds)
                        .in(ClaimApply::getApplyStatus,
                                ClaimStatus.APPROVED_WAITING_PICKUP.getCode(),
                                ClaimStatus.LOCKED.getCode(),
                                ClaimStatus.COMPLETED.getCode()));
                for (ClaimApply apply : mine) {
                    approvedItemIds.add(apply.getItemId());
                }
            }
        }

        return items.stream()
                .map(item -> {
                    FoundItemVO vo = FoundItemVO.fromEntity(
                            item,
                            founderNames.get(item.getFounderId()),
                            dropPointNames.get(item.getDropPointId()),
                            isNewUser(foundersById.get(item.getFounderId()), item));
                    boolean canSeePoint = isSystemAdmin
                            || (currentUserId != null && Objects.equals(item.getFounderId(), currentUserId))
                            || (currentUserId != null && item.getDropPointId() != null
                                    && Objects.equals(pointAdminIdByPoint.get(item.getDropPointId()), currentUserId))
                            || approvedItemIds.contains(item.getId());
                    if (!canSeePoint) {
                        vo.setDropPointName(null);
                        vo.setPointLocked(true);
                        return vo;
                    }
                    Long adminId = pointAdminIdByPoint.get(item.getDropPointId());
                    User admin = adminId == null ? null : pointAdmins.get(adminId);
                    if (admin != null) {
                        vo.setDropPointAdminName(admin.getRealName());
                        vo.setDropPointAdminPhone(admin.getPhone());
                    }
                    return vo;
                })
                .collect(Collectors.toList());
"""
t = t.replace(old_map, new_map)

io.open(p, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)
print('backend point visibility patched')
