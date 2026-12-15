# -*- coding: utf-8 -*-
"""改回用户口径：
1) 找回 = 只改丢失管理状态（线下自取），不重新公开、不重开认领
2) 丢失工单走标准「处置积分」入口，确定即结案·通过
"""
import io, os

BROOT = r"D:\codex\codex-data\schoollose\backend\src\main\java\com\school\lostfound"
FROOT = r"D:\codex\codex-data\schoollose\frontend\src"


def patch(base, path, pairs):
    full = os.path.join(base, path)
    raw = io.open(full, encoding='utf-8', newline='').read()
    crlf = '\r\n' in raw
    t = raw.replace('\r\n', '\n')
    for old, new in pairs:
        assert t.count(old) == 1, '%s anchor=%d %s' % (path, t.count(old), old[:60])
        t = t.replace(old, new)
    io.open(full, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)
    print('patched', path)


# ---------- 后端：lostRecovered 只改状态 ----------
patch(BROOT, r"service\impl\DropPointServiceImpl.java", [(
    """        com.baomidou.mybatisplus.core.conditions.update.LambdaUpdateWrapper<FoundItem> updateWrapper =
                new com.baomidou.mybatisplus.core.conditions.update.LambdaUpdateWrapper<>();
        updateWrapper.eq(FoundItem::getId, itemId)
                .set(FoundItem::getItemStatus, ItemStatus.PUBLIC.getCode())
                .set(FoundItem::getClaimedAt, null)
                // 找回后从头计时：不重置的话，丢失前已超期的件一公开就会被超期任务收走
                .set(FoundItem::getPublishedAt, LocalDateTime.now())
                .set(FoundItem::getLostRecoveredAt, LocalDateTime.now())
                .set(FoundItem::getExpireWarningSent, 0);
        foundItemMapper.update(null, updateWrapper);

        Long publisherId = item.getActualFounderId() != null ? item.getActualFounderId() : item.getFounderId();
        messageService.push(publisherId, "丢失件已找回 · 重新公开待认领",
                "此前判为「丢失待查」的物品「" + item.getTitle() + "」已由「" + dropPoint.getName()
                        + "」找回并重新公开待认领，公开时间已重新计时。物品归属仍为你。",
                "RETURN", item.getId(), null);

        ClaimApply lastApply = latestApplyOfItem(itemId);
        if (lastApply != null && lastApply.getClaimerId() != null) {
            messageService.push(lastApply.getClaimerId(), "丢失件已找回 · 可重新申请",
                    "物品「" + item.getTitle() + "」已由「" + dropPoint.getName()
                            + "」找回并重新公开。你此前那次认领因物品丢失已终止，现在可以重新提交认领申请。",
                    "RETURN", item.getId(), lastApply.getId());
        }
        log.info("丢失件找回重新公开：itemId={}, dropPointId={}, operator={}", itemId, dropPointId, operatorId);
        return "PUBLIC";""",
    """        if (item.getLostRecoveredAt() != null) {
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

        ClaimApply lastApply = latestApplyOfItem(itemId);
        if (lastApply != null && lastApply.getClaimerId() != null) {
            messageService.push(lastApply.getClaimerId(), "丢失件已找回 · 请线下联系站点",
                    "物品「" + item.getTitle() + "」已由「" + dropPoint.getName()
                            + "」找回。你不需要在系统里重新申请，直接联系站点约定时间取回即可。",
                    "RETURN", item.getId(), lastApply.getId());
        }
        log.info("丢失件标记找回（线下自取）：itemId={}, dropPointId={}, operator={}", itemId, dropPointId, operatorId);
        return "RECOVERED";"""),
])

# 接口注释
patch(BROOT, r"service\DropPointService.java", [(
    """    /** 丢失待查物品找回：丢失(8) → 重新公开(1)，重置公开计时与预警；原认领已终止，找回后可重新申请 */""",
    """    /** 丢失待查物品找回：只把丢失管理标成「已找回」，物品不重新公开、不重开认领，实物线下自取 */"""),
])

# 控制器回执文案
patch(BROOT, r"controller\DropPointController.java", [(
    """        return Result.success("已标记为已找回：物品重新公开待认领，公开时间重新计时", outcome);""",
    """        return Result.success("已标记为已找回：物品不再重新公开，实物请线下联系站点取回", outcome);"""),
])

# ---------- 前端：点位工作台按钮语义 ----------
patch(FROOT, r"views\PointAdminView.vue", [
    (
        """                <el-button v-if="row.item.itemStatus === 8" type="success" size="small" :loading="lostRecoveredLoading" @click="handleLostRecovered(row)">已找回·重新公开</el-button>""",
        """                <el-button v-if="row.item.itemStatus === 8" type="success" size="small" :loading="lostRecoveredLoading" @click="handleLostRecovered(row)">已找回·线下自取</el-button>"""),
    (
        """      `确认「${row.item.title}」实物已找回？找到后会重新公开待认领，公开时间重新计时；此前那次认领已终止，认领人（及其他人）可以重新申请。`,
      '已找回 · 重新公开',
      { confirmButtonText: '已找回，重新公开', cancelButtonText: '再确认一下', type: 'success' }""",
        """      `确认「${row.item.title}」实物已找回？\\n找回后：丢失管理里这条改为「已找回」，物品不再重新公开、也不再走线上认领，由失主线下联系站点取回。`,
      '标记已找回 · 线下自取',
      { confirmButtonText: '确认已找回', cancelButtonText: '再确认一下', type: 'success' }"""),
    (
        """    ElMessage.success('已标记为已找回：物品重新公开待认领，公开时间已重新计时')""",
        """    ElMessage.success('已标记为已找回：物品不再重新公开，实物由失主线下取回')"""),
])

# ---------- 前端：申诉工单恢复统一的「处置积分」 ----------
patch(FROOT, r"views\AdminView.vue", [
    (
        """                <el-button
                  v-if="row.status === 4 && row.siteDispose === 'LOST'"
                  link
                  type="danger"
                  @click="confirmLostDirect(row)"
                >
                  确认丢失 · 结案
                </el-button>
                <el-button v-else-if="row.status === 4" link type="primary" @click="openDisputeCredit(row)">
                  处置积分
                </el-button>""",
        """                <el-button v-if="row.status === 4" link type="primary" @click="openDisputeCredit(row)">
                  处置积分
                </el-button>"""),
    # 丢失单的积分弹窗说明：无需回滚，点确认即结案通过
    (
        """    note: suggest.length ? '' : '按站点结论执行：本单无需回滚积分，确认结案。'""",
        """    note: suggest.length
      ? ''
      : (row.siteDispose === 'LOST'
        ? '按站点结论执行：本单无需回滚积分，确认后工单结案·通过；物品留在「丢失管理」未找回，找回后按线下自取处理。'
        : '按站点结论执行：本单无需回滚积分，确认结案。')"""),
    # 删掉独立的一键函数（已改回统一入口）
    (
        """/** 丢失类工单不走积分弹窗：点确定即结案·通过，物品直接进丢失管理的「未找回」 */
const confirmLostDirect = async (row: any) => {
  try {
    await ElMessageBox.confirm(
      `确认「${row.itemTitle || '该物品'}」未能找回？\\n点确定后：工单直接结案·通过，物品进入「丢失管理」未找回区，无需回滚积分，申诉人与站点都会收到回执。`,
      '确认丢失 · 结案',
      { type: 'warning', confirmButtonText: '确定', cancelButtonText: '取消' }
    )
  } catch {
    return
  }
  try {
    await disputeApi.applyCredit(row.id, {
      action: 'EXECUTE',
      note: '站点核查确认实物未能找回，本单按丢失结案（无需回滚积分）。'
    })
    ElMessage.success('已确认丢失：工单结案·通过，物品已进入丢失管理')
    await loadAdminDisputes()
    if (activeTab.value === 'lost') await loadLostItems()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.message || '确认失败')
  }
}

""",
        """"""),
    # 从点位页跳过来：丢失单也正常打开积分弹窗（和其它纠纷一致）
    (
        """      // 丢失类不走积分处置：留在列表里点「确认丢失 · 结案」，避免又弹一个「无需回滚」的积分框
      if (row && row.status === 4 && row.siteDispose !== 'LOST') openDisputeCredit(row as any)""",
        """      if (row && row.status === 4) openDisputeCredit(row as any)"""),
    # 丢失管理：找回只改状态，文案同步
    (
        """      `确认「${row.title}」已经找回？\\n确认后：物品重新公开待认领、公开时间重新计时，此前因丢失终止的认领人可再次申请。`,
      '标记已找回 · 重新公开',
      { type: 'success', confirmButtonText: '确认找回', cancelButtonText: '再想想' }""",
        """      `确认「${row.title}」已经找回？\\n确认后：只把丢失管理这条改成「已找回」，物品不重新公开、也不重开线上认领，由失主线下联系站点取回。`,
      '标记已找回 · 线下自取',
      { type: 'success', confirmButtonText: '确认找回', cancelButtonText: '再想想' }"""),
    (
        """    ElMessage.success('已标记找回：物品重新公开待认领')""",
        """    ElMessage.success('已标记找回：这条转入「已找回」，实物由失主线下取回')"""),
    (
        """                <div v-if="row.itemStatus === 1" class="sub-meta">已重新公开待认领</div>
                <div v-else-if="row.itemStatus === 3" class="sub-meta">找回后已被领取</div>""",
        """                <div v-if="row.lostRecoveredAt" class="sub-meta">线下已交还/可取，不再走线上认领</div>"""),
    (
        """              站点把工单判成「丢失待查」后，物品进这里收尾：未找回可以选择「已找回 · 重新公开」或「确认丢失 · 归档」；找回后物品自动回到公开待认领，曾因丢失终止的认领人可重新申请。""",
        """              站点把工单判成「丢失待查」后，物品进这里收尾：未找回可以标「已找回」（线下交还，不重开线上认领）或「确认丢失」（归档结束）。这里只改状态，不产生新的认领流程。"""),
])

print('DONE')
