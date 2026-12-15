# -*- coding: utf-8 -*-
"""列表页投放点筛选只对管理侧展示"""
import io

p = r"D:\codex\codex-data\schoollose\frontend\src\views\ItemListView.vue"
raw = io.open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
t = raw.replace('\r\n', '\n')

old = """      <el-select v-model="queryForm.dropPointId" placeholder="全部投放点" clearable style="width: 150px" @change="handleSearch">"""
new = """      <el-select v-if="userStore.isAdmin || userStore.isPointAdmin" v-model="queryForm.dropPointId" placeholder="全部投放点" clearable style="width: 150px" @change="handleSearch">"""
assert t.count(old) == 1, t.count(old)
t = t.replace(old, new)

io.open(p, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)
print('list point filter restricted')
