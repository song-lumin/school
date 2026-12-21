# -*- coding: utf-8 -*-
"""staff 账号不再提供个人认领/申诉入口：头像下拉里的两项一并移除"""
import io

p = r'D:\codex\codex-data\schoollose\frontend\src\views\LayoutView.vue'
s = io.open(p, encoding='utf-8').read()

old_drop = """                  <el-dropdown-item v-if="userStore.isAdmin || userStore.isPointAdmin" command="claims">我的认领</el-dropdown-item>
                  <el-dropdown-item v-if="userStore.isAdmin || userStore.isPointAdmin" command="feedback">反馈中心</el-dropdown-item>
"""
assert old_drop in s, 'dropdown items not found'
s = s.replace(old_drop, '', 1)

old_cmd = """  } else if (command === 'claims') {
    router.push('/claims')
  } else if (command === 'feedback') {
    router.push('/feedback')
  }"""
assert old_cmd in s, 'handleCommand branches not found'
s = s.replace(old_cmd, '', 1)

io.open(p, 'w', encoding='utf-8', newline='').write(s)
print('removed staff personal entries')
