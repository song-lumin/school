# -*- coding: utf-8 -*-
"""详情页：把「关闭启事」改成「删除启事（已找到）」，口径统一为自行下架"""
import io

p = r"D:\codex\codex-data\schoollose\frontend\src\views\LostNoticeDetailView.vue"
raw = io.open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
t = raw.replace('\r\n', '\n')

pairs = [
    ('''@click="handleClose">关闭启事</el-button>''',
     '''@click="handleClose">已找到 · 删除启事</el-button>'''),
    ("""    await ElMessageBox.confirm('确定关闭这条寻物启事吗？', '提示', {""",
     """    await ElMessageBox.confirm('已经找到了、不再需要寻找？删除后这条会从公开列表里撤下，你仍能在「被下架申诉」里看到并修改重提。', '删除启事', {"""),
    ("""    ElMessage.success('已关闭')""",
     """    ElMessage.success('已删除，这条从公开列表撤下')"""),
]
for old, new in pairs:
    assert t.count(old) == 1, old[:40]
    t = t.replace(old, new)

io.open(p, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)
print('detail view patched')
