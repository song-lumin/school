# -*- coding: utf-8 -*-
"""点位工作台丢失物品：只留一个「找回」按钮，点一下即生效，删掉「确认丢失·归档」与全部确认文案"""
import io
import re

p = r"D:\codex\codex-data\schoollose\frontend\src\views\PointAdminView.vue"
raw = io.open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
t = raw.replace('\r\n', '\n')

# 1) 按钮：文案改为「找回」，删掉「已在丢失管理标为已找回」文字与「确认丢失·归档」按钮
old_btns = """                <el-button v-if="row.item.itemStatus === 8 && !row.item.lostRecoveredAt" type="success" size="small" :loading="lostRecoveredLoading" @click="handleLostRecovered(row)">已找回·线下自取</el-button>
                <span v-if="row.item.itemStatus === 8 && row.item.lostRecoveredAt" class="sub-text" style="margin-right:8px">已在丢失管理标为「已找回」</span>
                <el-button v-if="row.item.itemStatus === 8" type="danger" size="small" plain :loading="lostConfirmLoading" @click="handleLostConfirmed(row)">确认丢失·归档</el-button>
"""
assert t.count(old_btns) == 1
new_btns = """                <el-button v-if="row.item.itemStatus === 8 && !row.item.lostRecoveredAt" type="success" size="small" :loading="lostRecoveredLoading" @click="handleLostRecovered(row)">找回</el-button>
"""
t = t.replace(old_btns, new_btns)

# 2) handleLostRecovered：去掉确认弹窗，点一下直接生效，提示只一句
start = t.index('const handleLostRecovered = async (row: InventoryRow) => {')
end = t.index('const handleLostConfirmed = async (row: InventoryRow) => {')
new_recovered = """const handleLostRecovered = async (row: InventoryRow) => {
  if (!selectedPointId.value) return
  lostRecoveredLoading.value = true
  try {
    await dropPointApi.lostRecovered(selectedPointId.value, row.item.id)
    ElMessage.success('已标记为「找到」')
    fetchAll()
  } finally { lostRecoveredLoading.value = false }
}

"""
t = t[:start] + new_recovered + t[end:]

# 3) 删掉 handleLostConfirmed 整个函数
start = t.index('const handleLostConfirmed = async (row: InventoryRow) => {')
end = t.index('/** 系统管理员视角：本页只核事实')
t = t[:start] + t[end:]

# 4) 删掉 lostConfirmLoading 这一行
t = t.replace('const lostConfirmLoading = ref(false)\n', '')

assert 'handleLostConfirmed' not in t
assert 'lostConfirmLoading' not in t
assert '确认丢失' not in t

io.open(p, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)
print('point-admin lost buttons simplified')
