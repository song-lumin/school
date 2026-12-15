# -*- coding: utf-8 -*-
"""前端：失主已取走入口 + 手动巡检接口"""
import io
import sys

ROOT = r"D:\codex\codex-data\schoollose"


def patch(rel, pairs):
    p = ROOT + "\\" + rel
    raw = io.open(p, "r", encoding="utf-8", newline="").read()
    crlf = "\r\n" in raw
    text = raw.replace("\r\n", "\n")
    for tag, old, new in pairs:
        n = text.count(old)
        if n != 1:
            print("FAIL %s / %s count=%d" % (rel, tag, n))
            sys.exit(1)
        text = text.replace(old, new)
        print("OK %s / %s" % (rel, tag))
    io.open(p, "w", encoding="utf-8", newline="").write(
        text.replace("\n", "\r\n") if crlf else text)


# ---------- api ----------
patch(r"frontend\src\api\index.ts", [
    ("lostTaken",
     """  /** 丢失管理清单：all / pending(未找回) / recovered(已找回) / closed(已确认丢失) */""",
     """  /** 失主已取走：找回之后的最后一步，奖励按件只结算一次，满 7 天自动归档 */
  lostTaken(itemId: number | string) {
    return request.put<any, ApiResponse<string>>(`/drop-points/lost/${itemId}/taken`)
  },

  /** 丢失管理清单：all / pending(未找回) / recovered(已找回) / closed(已确认丢失) */"""),

    ("lostSweep",
     """  getExpireWarnings() {""",
     """  /** 手动跑一次丢失件巡检：3 天催办 / 30 天归档 / 取走后 7 天归档（演示与补跑用） */
  lostSweep() {
    return request.post<any, ApiResponse<any>>('/admin/lost/sweep')
  },

  getExpireWarnings() {"""),
])

# ---------- 类型 ----------
patch(r"frontend\src\types\index.ts", [
    ("found-item",
     """  takedownReason?: string | null
  appealStatus?: number | null
}""",
     """  takedownReason?: string | null
  appealStatus?: number | null
  /** 判为丢失的时间 */
  lostAt?: string | null
  /** 已找回时间 */
  lostRecoveredAt?: string | null
  /** 失主已取走时间 */
  takenAt?: string | null
  /** 3 天催办时间 */
  lostRemindAt?: string | null
  /** 系统自动归档时间 */
  autoArchivedAt?: string | null
}"""),
])

# ---------- 点位工作台：已取走入口 ----------
patch(r"frontend\src\views\PointAdminView.vue", [
    ("status",
     """                <el-tag v-if="row.item.lostRecoveredAt" size="small" type="success">{{ formatTime(row.item.lostRecoveredAt) }} 已找回</el-tag>
                <el-tag v-else size="small" type="danger">丢失</el-tag>""",
     """                <el-tag v-if="row.item.takenAt" size="small" type="info">{{ formatTime(row.item.takenAt) }} 已取走</el-tag>
                <el-tag v-else-if="row.item.lostRecoveredAt" size="small" type="success">{{ formatTime(row.item.lostRecoveredAt) }} 已找回</el-tag>
                <el-tag v-else size="small" type="danger">丢失</el-tag>"""),

    ("buttons",
     """                <el-button v-if="!row.item.lostRecoveredAt" type="success" size="small" :loading="lostRecoveredLoading" @click="handleLostRecovered(row)">找回</el-button>
                <el-button type="danger" size="small" plain @click="openTakedownDialog(row)">管理员下架</el-button>""",
     """                <el-button v-if="!row.item.lostRecoveredAt" type="success" size="small" :loading="lostRecoveredLoading" @click="handleLostRecovered(row)">找回</el-button>
                <el-button v-else-if="!row.item.takenAt" type="primary" size="small" :loading="lostTakenLoading" @click="handleLostTaken(row)">失主已取走</el-button>
                <el-button type="danger" size="small" plain @click="openTakedownDialog(row)">管理员下架</el-button>"""),

    ("width", '<el-table-column label="操作" width="240" fixed="right">',
     '<el-table-column label="操作" width="286" fixed="right">'),

    ("ref",
     "const lostRecoveredLoading = ref(false)",
     "const lostRecoveredLoading = ref(false)\nconst lostTakenLoading = ref(false)"),

    ("handler",
     """    await dropPointApi.lostRecovered(selectedPointId.value, row.item.id)
    ElMessage.success('已标记为「找到」')
    fetchAll()
  } finally { lostRecoveredLoading.value = false }
}""",
     """    await dropPointApi.lostRecovered(selectedPointId.value, row.item.id)
    ElMessage.success('已标记为「找到」')
    fetchAll()
  } finally { lostRecoveredLoading.value = false }
}

/** 失主已取走：找回之后的最后一步，登记完这件就等系统归档 */
const handleLostTaken = async (row: InventoryRow) => {
  if (lostTakenLoading.value) return
  lostTakenLoading.value = true
  try {
    await dropPointApi.lostTaken(row.item.id)
    ElMessage.success('已登记失主取走')
    fetchAll()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.message || '登记失败')
  } finally { lostTakenLoading.value = false }
}"""),
])

# ---------- 管理工作台：丢失管理 ----------
patch(r"frontend\src\views\AdminView.vue", [
    ("status",
     """                <el-tag v-if="row.lostRecoveredAt" type="success" size="small">
                  找到 · {{ fmtDt(row.lostRecoveredAt) }}
                </el-tag>""",
     """                <el-tag v-if="row.takenAt" type="info" size="small">已取走 · {{ fmtDt(row.takenAt) }}</el-tag>
                <el-tag v-else-if="row.lostRecoveredAt" type="success" size="small">
                  找到 · {{ fmtDt(row.lostRecoveredAt) }}
                </el-tag>"""),

    ("button",
     """                  <el-button
                    v-if="!row.liabilityId"
                    link
                    type="warning\"""",
     """                  <el-button
                    v-if="row.itemStatus === 8 && row.lostRecoveredAt && !row.takenAt"
                    link
                    type="primary"
                    size="small"
                    :loading="takingLost === row.id"
                    @click="takeLost(row)"
                  >失主已取走</el-button>
                  <el-button
                    v-if="!row.liabilityId"
                    link
                    type="warning\""""),

    ("ref",
     "const flaggingCustody = ref<number | null>(null)",
     """const flaggingCustody = ref<number | null>(null)
const takingLost = ref<number | null>(null)
const takeLost = async (row: any) => {
  if (takingLost.value) return
  takingLost.value = row.id
  try {
    await dropPointApi.lostTaken(row.id)
    ElMessage.success('已登记失主取走')
    await loadLostItems()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.message || '登记失败')
  } finally {
    takingLost.value = null
  }
}"""),
])

print("FRONTEND DONE")
