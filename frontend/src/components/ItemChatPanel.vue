<template>
  <div class="icp">
    <div ref="boxEl" class="icp-box" :style="{ height: height + 'px' }">
      <div v-if="loading && !messages.length" class="icp-empty">加载中…</div>
      <div v-else-if="!messages.length" class="icp-empty">
        还没有对话。{{ roleHint }}
      </div>
      <div v-for="m in messages" :key="m.id" :class="['icp-row', m.mine ? 'right' : 'left']">
        <div class="icp-meta">{{ m.senderName || '用户' }} · {{ roleText(m.senderRole) }} · {{ fmtTime(m.createdAt) }}</div>
        <div :class="['icp-bubble', m.mine ? 'mine' : 'other']">{{ m.content }}</div>
      </div>
    </div>
    <div class="icp-input">
      <el-input
        v-model="draft"
        type="textarea"
        :rows="2"
        maxlength="500"
        show-word-limit
        :placeholder="placeholder"
        @keydown.enter.exact.prevent="handleSend"
      />
      <el-button type="primary" :loading="sending" @click="handleSend">发送</el-button>
    </div>
    <div class="icp-tip">{{ tip }}</div>
  </div>
</template>

<script setup lang="ts">
import { nextTick, onUnmounted, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { chatApi } from '@/api'

/**
 * 一物一会话的客服式对话面板：后端沿用 chat_message 的 item_id，
 * 成员是「失主 / 拾获者 / 该点位负责人 / 系统管理员」，消息永久留存。
 */
const props = withDefaults(defineProps<{
  itemId?: number | null
  height?: number
  roleHint?: string
  placeholder?: string
  tip?: string
  active?: boolean
}>(), {
  itemId: null,
  height: 260,
  roleHint: '有疑问直接在这里问站点，双方都会收到站内信提醒。',
  placeholder: '想跟站点说什么？例如：我是不是要先补认领申请 / 东西现在在哪个柜子。',
  tip: '对话长期留存：判丢、找回、取走之后都还能翻回来。',
  active: true
})

const messages = ref<any[]>([])
const draft = ref('')
const loading = ref(false)
const sending = ref(false)
const boxEl = ref<HTMLElement>()
let timer: any = null

const roleText = (role?: string) => {
  if (role === 'SYS_ADMIN') return '系统管理员'
  if (role === 'POINT_ADMIN') return '站点负责人'
  return '用户'
}

const fmtTime = (t?: string) => {
  if (!t) return ''
  return t.replace('T', ' ').slice(5, 16)
}

const scrollBottom = async () => {
  await nextTick()
  if (boxEl.value) boxEl.value.scrollTop = boxEl.value.scrollHeight
}

const load = async () => {
  if (!props.itemId) return
  loading.value = true
  try {
    const res = await chatApi.list({ itemId: props.itemId })
    messages.value = res.data || []
    await scrollBottom()
  } catch {
    // 不在会话范围内时不打扰（例如普通用户看别人物品的档案）
    messages.value = []
  } finally {
    loading.value = false
  }
}

const handleSend = async () => {
  if (!props.itemId) return
  const text = draft.value.trim()
  if (!text) { ElMessage.warning('先写一句再发'); return }
  sending.value = true
  try {
    await chatApi.send({ itemId: props.itemId, content: text })
    draft.value = ''
    await load()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.message || '发送失败')
  } finally {
    sending.value = false
  }
}

const startPolling = () => {
  stopPolling()
  load()
  timer = setInterval(load, 8000)
}
const stopPolling = () => {
  if (timer) { clearInterval(timer); timer = null }
}

watch(() => [props.itemId, props.active], () => {
  if (props.active && props.itemId) startPolling()
  else stopPolling()
}, { immediate: true })

onUnmounted(stopPolling)
</script>

<style scoped>
.icp-box {
  overflow-y: auto;
  padding: 8px 6px;
  background: #fafafa;
  border: 1px solid #ebeef5;
  border-radius: 4px;
}
.icp-empty {
  color: #909399;
  font-size: 13px;
  padding: 20px 8px;
  text-align: center;
  line-height: 1.7;
}
.icp-row { display: flex; flex-direction: column; margin-bottom: 10px; }
.icp-row.right { align-items: flex-end; }
.icp-row.left { align-items: flex-start; }
.icp-meta { font-size: 12px; color: #909399; margin-bottom: 3px; }
.icp-bubble {
  max-width: 78%;
  padding: 7px 11px;
  font-size: 13px;
  line-height: 1.7;
  white-space: pre-wrap;
  word-break: break-word;
  border-radius: 6px;
}
.icp-bubble.mine { background: #fdeceb; color: #303133; }
.icp-bubble.other { background: #ffffff; color: #303133; border: 1px solid #ebeef5; }
.icp-input { display: flex; gap: 8px; align-items: flex-end; margin-top: 8px; }
.icp-input .el-textarea { flex: 1; }
.icp-tip { font-size: 12px; color: #909399; margin-top: 6px; }
</style>