<template>
  <el-dialog
    :model-value="visible"
    title="丢失档案"
    :width="'min(820px, 94vw)'"
    top="6vh"
    @update:model-value="$emit('update:visible', $event)"
    @open="load"
  >
    <div v-loading="loading" class="lr-wrap">
      <template v-if="data">
        <!-- 一、判丢事实 -->
        <div class="lr-head">
          <div class="lr-title">
            <span class="lr-name">{{ data.title }}</span>
            <el-tag v-if="data.closeType === 'TAKEN'" size="small" type="success">已交付失主</el-tag>
            <el-tag v-else-if="data.closeType === 'VOIDED'" size="small" type="info">结论被驳回</el-tag>
            <el-tag v-else-if="data.closeType === 'ARCHIVED'" size="small" type="info">确认找不回</el-tag>
            <el-tag v-else-if="data.recoveredAt" size="small" type="warning">已找回 · 待取走</el-tag>
            <el-tag v-else size="small" type="danger">查找中</el-tag>
          </div>
          <div class="lr-sub">
            {{ data.category || '未分类' }} · 档案 #{{ data.id }} · 物品 #{{ data.itemId }}
          </div>
        </div>

        <el-descriptions :column="2" border size="small" class="lr-grid" label-width="104px">
          <el-descriptions-item label="何时丢">{{ fmt(data.lostAt) || '—' }}</el-descriptions-item>
          <el-descriptions-item label="谁判的">
            {{ data.lostByName || '系统' }}（{{ data.lostSourceLabel }}）
          </el-descriptions-item>
          <el-descriptions-item label="保管站点">{{ data.pointName || '—' }}</el-descriptions-item>
          <el-descriptions-item label="发布人（拾获）">{{ data.founderName || '—' }}</el-descriptions-item>
          <el-descriptions-item label="失主">
            {{ data.ownerName || data.ownerRealName || '未登记' }}
            <el-tag v-if="data.ownerUserId" size="small" type="success" effect="plain">平台账号</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="联系电话">
            <span v-if="data.ownerPhone" class="lr-phone">{{ data.ownerPhone }}</span>
            <span v-else class="lr-hint">未登记</span>
          </el-descriptions-item>
          <el-descriptions-item label="判丢依据" :span="2">
            {{ data.lostReason || '未填写' }}
          </el-descriptions-item>
          <el-descriptions-item label="失主自述" :span="2">
            <template v-if="data.selfSubmittedAt">
              <span>{{ selfSummary }}</span>
              <span class="lr-hint">失主 {{ fmt(data.selfSubmittedAt) }} 在「我的丢失」补的</span>
            </template>
            <span v-else class="lr-hint">失主还没在自己的「我的丢失」里补充丢失经过（不填也能走完流程）</span>
          </el-descriptions-item>
        </el-descriptions>

        <!-- 二、失主与联系方式：就两栏，失主姓名 + 联系电话 -->
        <div class="lr-section">
          <div class="lr-section-title">失主与联系方式</div>
          <el-form label-width="86px" size="small">
            <el-form-item label="失主">
              <el-autocomplete
                v-model="form.ownerName"
                :fetch-suggestions="queryOwners"
                clearable
                placeholder="写失主姓名；从下拉里选可关联平台账号"
                maxlength="50"
                style="width: 260px"
                @select="onPickOwner"
              >
                <template #default="{ item }">
                  <span>{{ item.realName || item.username }}</span>
                  <span class="lr-hint">{{ item.username }}</span>
                </template>
              </el-autocomplete>
              <el-tag v-if="form.ownerUserId" size="small" type="success" class="lr-owner-tag">已关联平台账号 · 可发站内信</el-tag>
              <span v-else class="lr-hint">只写姓名也能存，但站内信发不出去</span>
            </el-form-item>
            <el-form-item label="联系电话">
              <el-input
                v-model="form.ownerPhone"
                placeholder="11 位手机号，或带区号座机"
                maxlength="20"
                clearable
                style="width: 260px"
              />
              <span class="lr-hint">站点当面登记，失主来问时直接查这里</span>
            </el-form-item>
            <el-form-item>
              <el-button type="primary" size="small" :loading="saving" @click="save">保存档案</el-button>
              <el-button
                size="small"
                :loading="notifying"
                :disabled="!data.ownerUserId"
                @click="notifyOwner"
              >按档案通知失主</el-button>
              <span class="lr-hint">
                已通知 {{ data.notifyCount || 0 }} 次<template v-if="data.lastNotifiedAt">，最近 {{ fmt(data.lastNotifiedAt) }}</template>
              </span>
            </el-form-item>
          </el-form>
        </div>

        <!-- 三、客服沟通：一物一会话，失主也能在个人中心接着回 -->
        <div class="lr-section">
          <div class="lr-section-title">客服沟通（与失主 / 拾获者）</div>
          <ItemChatPanel
            :item-id="data.itemId"
            :height="220"
            :active="visible"
            role-hint="失主会在他自己的「我的丢失」里看到这里的每一句，也会收到站内信提醒。"
            placeholder="例如：东西现在在哪个柜子 / 需要失主补什么材料 / 什么时候来取。"
            tip="对话永久留存：判丢、找回、取走之后都还能翻回来。急事打电话（见上方联系电话），细节留在这里。"
          />
        </div>

        <!-- 四、取走登记：把 +1 结算给真正来拿的人 -->
        <div v-if="canTake" class="lr-section">
          <div class="lr-section-title">取走登记</div>
          <el-form label-width="86px" size="small">
            <el-form-item label="取走人">
              <el-select
                v-model="takeForm.takerUserId"
                filterable
                remote
                clearable
                reserve-keyword
                placeholder="按用户名 / 姓名搜索（线下路人取走可留空）"
                :remote-method="searchOwners"
                :loading="ownerLoading"
                style="width: 320px"
              >
                <el-option
                  v-for="u in ownerOptions"
                  :key="u.id"
                  :label="`${u.realName || u.username}（${u.username}）`"
                  :value="u.id"
                />
              </el-select>
              <el-input
                v-model="takeForm.takerName"
                placeholder="取走人姓名（选填）"
                maxlength="50"
                style="width: 220px; margin-left: 8px"
              />
            </el-form-item>
            <el-form-item label="交付说明">
              <el-input
                v-model="takeForm.handoverNote"
                type="textarea"
                :rows="2"
                maxlength="500"
                show-word-limit
                placeholder="证件核对情况、代领关系等；写清楚便于日后追溯"
              />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" size="small" :loading="taking" @click="submitTaken">登记取走</el-button>
              <span class="lr-hint">{{ takeHint }}</span>
            </el-form-item>
          </el-form>
        </div>

        <!-- 四、认领尝试 -->
        <div class="lr-section">
          <div class="lr-section-title">认领尝试（{{ data.claims?.length || 0 }}）</div>
          <el-table v-if="data.claims?.length" :data="data.claims" size="small" stripe>
            <el-table-column label="认领人" width="130">
              <template #default="{ row }">{{ row.claimerName || ('用户#' + row.claimerId) }}</template>
            </el-table-column>
            <el-table-column label="提交时间" width="150">
              <template #default="{ row }">{{ fmt(row.submitAt) }}</template>
            </el-table-column>
            <el-table-column label="状态" width="100">
              <template #default="{ row }">
                <el-tag size="small" :type="row.applyStatus === 1 ? 'success' : row.applyStatus === 4 ? 'warning' : 'info'">
                  {{ row.applyStatusLabel }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="说明" min-width="220">
              <template #default="{ row }">
                <span class="lr-ellipsis">{{ row.rejectReason || '—' }}</span>
              </template>
            </el-table-column>
          </el-table>
          <div v-else class="lr-hint">这件物品没有认领记录 —— 判丢后按「找回 · 线下自取」处理，取走时在下面补登是谁拿走的。</div>
        </div>

        <!-- 五、处置轨迹 -->
        <div class="lr-section">
          <div class="lr-section-title">处置轨迹</div>
          <el-timeline v-if="data.timeline?.length">
            <el-timeline-item
              v-for="(t, i) in data.timeline"
              :key="i"
              :timestamp="fmt(t.at)"
              placement="top"
              size="normal"
            >
              <b>{{ t.label }}</b>
              <span class="lr-tl-detail">{{ t.detail }}</span>
            </el-timeline-item>
          </el-timeline>
          <div v-else class="lr-hint">暂无轨迹</div>
        </div>
      </template>
    </div>

    <template #footer>
      <el-button @click="$emit('update:visible', false)">关闭</el-button>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { dropPointApi, lostRecordApi } from '@/api'
import ItemChatPanel from '@/components/ItemChatPanel.vue'

const props = defineProps<{
  visible: boolean
  itemId: number | null
}>()

const emit = defineEmits<{
  'update:visible': [value: boolean]
  changed: []
}>()

const loading = ref(false)
const saving = ref(false)
const notifying = ref(false)
const taking = ref(false)
const ownerLoading = ref(false)
const data = ref<any>(null)
const ownerOptions = ref<any[]>([])

const form = reactive<{
  ownerUserId: number | null
  ownerName: string
  ownerPhone: string
}>({ ownerUserId: null, ownerName: '', ownerPhone: '' })

const takeForm = reactive<{ takerUserId: number | null; takerName: string; handoverNote: string }>({
  takerUserId: null,
  takerName: '',
  handoverNote: ''
})

const canTake = computed(() => {
  const d = data.value
  return !!d && d.itemStatus === 8 && !!d.recoveredAt && !d.takenAt
})

const takeHint = computed(() => {
  if (!data.value) return ''
  if (data.value.takerUserId) return '认领 +1 会结算给选中的这位'
  return '不选平台账号也可以登记，只是 +1 没有归属（不会错发）'
})

const selfSummary = computed(() => {
  const d = data.value
  if (!d) return ''
  const parts: string[] = []
  if (d.selfLostAt) parts.push('丢于 ' + fmt(d.selfLostAt))
  if (d.selfLostPlace) parts.push('地点：' + d.selfLostPlace)
  if (d.selfLostDesc) parts.push('经过：' + d.selfLostDesc)
  return parts.join(' · ')
})

const fmt = (v?: string | null) => {
  if (!v) return ''
  return String(v).replace('T', ' ').slice(0, 16)
}

const syncForm = () => {
  const d = data.value
  if (!d) return
  form.ownerUserId = d.ownerUserId ?? null
  form.ownerName = d.ownerName || d.ownerRealName || ''
  form.ownerPhone = d.ownerPhone || ''
  if (d.ownerUserId) {
    ownerOptions.value = [{ id: d.ownerUserId, username: d.ownerUserName, realName: d.ownerRealName || d.ownerName }]
  }
}

const load = async () => {
  if (!props.itemId) return
  loading.value = true
  try {
    const r = await lostRecordApi.get(props.itemId)
    if (r.code !== 200) {
      ElMessage.error(r.message || '档案加载失败')
      return
    }
    data.value = r.data
    syncForm()
  } finally {
    loading.value = false
  }
}

const searchOwners = async (keyword: string) => {
  if (!keyword || keyword.trim().length < 1) return
  ownerLoading.value = true
  try {
    const r = await lostRecordApi.searchOwners(keyword.trim())
    ownerOptions.value = r.code === 200 ? r.data : []
  } finally {
    ownerLoading.value = false
  }
}

/** 失主输入框的联想：边打字边查平台账号，选中就把 id 挂上 */
const queryOwners = async (keyword: string, cb: (items: any[]) => void) => {
  if (!keyword || !keyword.trim()) {
    cb([])
    return
  }
  try {
    const r = await lostRecordApi.searchOwners(keyword.trim())
    const list = r.code === 200 ? (r.data || []) : []
    cb(list.map((u: any) => ({ ...u, value: `${u.realName || u.username}（${u.username}）` })))
  } catch {
    cb([])
  }
}

const onPickOwner = (item: any) => {
  form.ownerUserId = item.id
  form.ownerName = item.realName || item.username || form.ownerName
}

const save = async () => {
  if (!props.itemId) return
  // 电话只做基本格式校验，留空表示不登记
  const phone = (form.ownerPhone || '').replace(/\s/g, '')
  if (phone && !/^1[3-9]\d{9}$/.test(phone) && !/^0\d{2,3}-?\d{7,8}$/.test(phone)) {
    ElMessage.warning('电话请填 11 位手机号，或带区号的座机（如 020-88886666）')
    return
  }
  saving.value = true
  try {
    const r = await lostRecordApi.update(props.itemId, {
      ownerUserId: form.ownerUserId ?? 0,
      ownerName: form.ownerName || null,
      ownerPhone: phone || '',
    })
    if (r.code !== 200) {
      ElMessage.error(r.message || '保存失败')
      return
    }
    data.value = r.data
    syncForm()
    ElMessage.success('档案已更新')
    emit('changed')
  } finally {
    saving.value = false
  }
}

const notifyOwner = async () => {
  if (!props.itemId) return
  notifying.value = true
  try {
    const r = await lostRecordApi.notify(props.itemId)
    if (r.code !== 200) {
      ElMessage.error(r.message || '通知失败')
      return
    }
    data.value = r.data
    syncForm()
    ElMessage.success('已按档案给失主发出一条平台通知')
  } finally {
    notifying.value = false
  }
}

const submitTaken = async () => {
  if (!props.itemId) return
  taking.value = true
  try {
    const r = await dropPointApi.lostTaken(props.itemId, {
      takerUserId: takeForm.takerUserId ?? null,
      takerName: takeForm.takerName || undefined,
      handoverNote: takeForm.handoverNote || undefined
    })
    if (r.code !== 200) {
      ElMessage.error(r.message || '登记失败')
      return
    }
    ElMessage.success(r.message || '已登记取走')
    await load()
    emit('changed')
  } finally {
    taking.value = false
  }
}
</script>

<style scoped>
.lr-wrap { min-height: 120px; }
.lr-head { margin-bottom: 12px; }
.lr-title { display: flex; align-items: center; gap: 8px; }
.lr-name { font-size: 16px; font-weight: 600; }
.lr-sub { margin-top: 4px; color: #909399; font-size: 12px; }
.lr-grid { margin-bottom: 4px; }
.lr-section { margin-top: 16px; padding-top: 12px; border-top: 1px dashed #ebeef5; }
.lr-section-title { font-size: 14px; font-weight: 600; margin-bottom: 10px; color: #303133; }
.lr-hint { margin-left: 8px; color: #909399; font-size: 12px; }
.lr-phone { font-variant-numeric: tabular-nums; font-weight: 600; color: #22302a; }
.lr-owner-tag { margin-left: 8px; }
.lr-ellipsis { display: inline-block; max-width: 100%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.lr-tl-detail { margin-left: 8px; color: #606266; font-size: 12px; }
</style>