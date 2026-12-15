# -*- coding: utf-8 -*-
"""物品详情管理员视图：单件「提醒发布人审核」+ 代审按钮文案"""
import io
import sys

ROOT = r"D:\codex\codex-data\schoollose"


def load(p):
    return io.open(p, "r", encoding="utf-8", newline="").read()


def save(p, s, crlf):
    io.open(p, "w", encoding="utf-8", newline="").write(s.replace("\n", "\r\n") if crlf else s)


def patch(rel, pairs):
    p = ROOT + "\\" + rel
    raw = load(p)
    crlf = "\r\n" in raw
    text = raw.replace("\r\n", "\n")
    for tag, old, new in pairs:
        n = text.count(old)
        if n != 1:
            print("FAIL %s / %s count=%d" % (rel, tag, n))
            sys.exit(1)
        text = text.replace(old, new)
        print("OK %s / %s" % (rel, tag))
    save(p, text, crlf)


# ---------- 后端：接口 ----------
patch(r"backend\src\main\java\com\school\lostfound\service\AdminService.java", [
    ("decl", "    int remindPending(String type);",
     "    int remindPending(String type);\n\n"
     "    /** 单件物品认领催办：只提醒该物品的发布人，返回提醒人数（0 或 1） */\n"
     "    int remindItemClaims(Long itemId);"),
])

patch(r"backend\src\main\java\com\school\lostfound\service\impl\AdminServiceImpl.java", [
    ("impl",
     "    @Override\n    @Transactional\n    public int remindPending(String type) {",
     """    @Override
    public int remindItemClaims(Long itemId) {
        FoundItem item = foundItemMapper.selectById(itemId);
        if (item == null) {
            throw new BusinessException(404, "物品不存在");
        }
        List<ClaimApply> pending = claimApplyMapper.selectList(new LambdaQueryWrapper<ClaimApply>()
                .eq(ClaimApply::getItemId, itemId)
                .eq(ClaimApply::getApplyStatus, ClaimStatus.PENDING.getCode()));
        if (pending.isEmpty()) {
            return 0;
        }
        Long founderId = item.getActualFounderId() != null ? item.getActualFounderId() : item.getFounderId();
        if (founderId == null) {
            return 0;
        }
        messageService.push(founderId,
                "有 " + pending.size() + " 条认领申请待你审核",
                "物品《" + item.getTitle() + "》有人申请认领。请到「我的认领」同意或驳回；"
                        + "逾期不处理，管理员会代为审核，代审单取件后不再发认领积分。",
                "CLAIM_REMIND", itemId, pending.get(0).getId());
        return 1;
    }

    @Override
    @Transactional
    public int remindPending(String type) {"""),
])

patch(r"backend\src\main\java\com\school\lostfound\controller\AdminController.java", [
    ("endpoint",
     """        int sent = adminService.remindPending(type);
        return Result.success(sent == 0 ? "当前没有待办，无需提醒" : "已提醒 " + sent + " 人", sent);
    }""",
     """        int sent = adminService.remindPending(type);
        return Result.success(sent == 0 ? "当前没有待办，无需提醒" : "已提醒 " + sent + " 人", sent);
    }

    /** 物品详情的管理员视图：只催办这一件的发布人 */
    @PostMapping("/items/{itemId}/remind-claims")
    public Result<Integer> remindItemClaims(@PathVariable Long itemId) {
        int sent = adminService.remindItemClaims(itemId);
        return Result.success(sent == 0 ? "该物品没有待审核的申请" : "已提醒发布人审核", sent);
    }"""),
])

# ---------- 前端：api ----------
patch(r"frontend\src\api\index.ts", [
    ("remindItemClaims",
     """  /** type=CLAIM 提醒物品发布人审认领；type=DISPUTE 提醒点位负责人处理工单 */
  remindPending(type: 'CLAIM' | 'DISPUTE') {
    return request.post<any, ApiResponse<number>>('/admin/remind-pending', null, { params: { type } })
  },""",
     """  /** type=CLAIM 提醒物品发布人审认领；type=DISPUTE 提醒点位负责人处理工单 */
  remindPending(type: 'CLAIM' | 'DISPUTE') {
    return request.post<any, ApiResponse<number>>('/admin/remind-pending', null, { params: { type } })
  },

  /** 物品详情的管理员视图：只催办这一件的发布人 */
  remindItemClaims(itemId: number | string) {
    return request.post<any, ApiResponse<number>>(`/admin/items/${itemId}/remind-claims`)
  },"""),
])

# ---------- 前端：详情页 ----------
patch(r"frontend\src\views\ItemDetailView.vue", [
    ("heading",
     """          <div v-if="!isMyItem" class="proxy-note">
            管理员代审：点「同意」会先给发布人和站点各发一条提醒；代审单取件后不发认领积分（拾获 +3 照发）。
          </div>
        </div>""",
     """          <div v-if="!isMyItem" class="proxy-note">
            管理员代审：点「同意」会先给发布人和站点各发一条提醒；代审单取件后不发认领积分（拾获 +3 照发）。
          </div>
          <div
            v-if="!isMyItem && pendingClaimCount > 0"
            style="display: flex; align-items: center; gap: 10px;"
          >
            <span style="font-size: 13px; color: #b06a1f;">待审核 {{ pendingClaimCount }} 条</span>
            <el-button size="small" type="warning" plain :loading="reminding" @click="remindFounder">
              提醒发布人审核
            </el-button>
          </div>
        </div>"""),

    ("empty",
     '<el-empty description="暂无申请" v-if="claims.length === 0" :image-size="60" />',
     '<el-empty\n          :description="isMyItem ? \'暂无申请\' : \'暂无申请：有人申请后可在这里提醒发布人，或直接代审\'"\n          v-if="claims.length === 0"\n          :image-size="60"\n        />'),

    ("actions",
     """          <el-table-column label="操作" width="150">
            <template #default="{ row }">
              <template v-if="row.applyStatus === 0">
                <el-button link type="success" @click="handleApprove(row)">同意</el-button>
                <el-button link type="danger" @click="openRejectDialog(row)">驳回</el-button>
              </template>
            </template>
          </el-table-column>""",
     """          <el-table-column label="操作" width="172">
            <template #default="{ row }">
              <template v-if="row.applyStatus === 0">
                <el-button link type="success" @click="handleApprove(row)">
                  {{ isMyItem ? '同意' : '代为同意' }}
                </el-button>
                <el-button link type="danger" @click="openRejectDialog(row)">
                  {{ isMyItem ? '驳回' : '代为驳回' }}
                </el-button>
              </template>
            </template>
          </el-table-column>"""),

    ("script",
     """const claimsForbidden = ref(false)""",
     """const claimsForbidden = ref(false)
const reminding = ref(false)
const pendingClaimCount = computed(() => claims.value.filter(c => c.applyStatus === 0).length)
const remindFounder = async () => {
  if (reminding.value) return
  reminding.value = true
  try {
    const res = await adminApi.remindItemClaims(itemId.value)
    ElMessage.success(res.data ? '已提醒发布人审核' : '该物品没有待审核的申请')
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.message || '提醒失败')
  } finally {
    reminding.value = false
  }
}"""),

    ("import",
     "import { foundItemApi, claimApi, lostNoticeApi, reportApi, moderationApi } from '@/api'",
     "import { foundItemApi, claimApi, lostNoticeApi, reportApi, moderationApi, adminApi } from '@/api'"),
])

print("ALL DONE")
