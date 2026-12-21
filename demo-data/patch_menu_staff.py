# -*- coding: utf-8 -*-
"""管理员/站点账号：导航去掉认领管理、反馈中心，改挂在工作台后面；功能入口移到头像下拉"""
import io

p = r'D:\codex\codex-data\schoollose\frontend\src\views\LayoutView.vue'
s = io.open(p, encoding='utf-8').read()

old1 = '          <el-menu-item index="/claims" v-if="userStore.isLoggedIn">认领管理</el-menu-item>'
new1 = '          <el-menu-item index="/claims" v-if="userStore.isLoggedIn && !userStore.isAdmin && !userStore.isPointAdmin">认领管理</el-menu-item>'
assert old1 in s, 'claims menu not found'
s = s.replace(old1, new1, 1)

old2 = '          <el-menu-item index="/feedback" v-if="userStore.isLoggedIn">反馈中心</el-menu-item>'
new2 = '          <el-menu-item index="/feedback" v-if="userStore.isLoggedIn && !userStore.isAdmin && !userStore.isPointAdmin">反馈中心</el-menu-item>'
assert old2 in s, 'feedback menu not found'
s = s.replace(old2, new2, 1)

old3 = '''                  <el-dropdown-item v-if="userStore.isAdmin || userStore.isPointAdmin" command="archive">留档区</el-dropdown-item>'''
new3 = '''                  <el-dropdown-item v-if="userStore.isAdmin || userStore.isPointAdmin" command="claims">我的认领</el-dropdown-item>
                  <el-dropdown-item v-if="userStore.isAdmin || userStore.isPointAdmin" command="feedback">反馈中心</el-dropdown-item>
                  <el-dropdown-item v-if="userStore.isAdmin || userStore.isPointAdmin" command="archive">留档区</el-dropdown-item>'''
assert old3 in s, 'archive dropdown not found'
s = s.replace(old3, new3, 1)

old4 = """  } else if (command === 'archive') {
    router.push('/archive')
  }"""
new4 = """  } else if (command === 'archive') {
    router.push('/archive')
  } else if (command === 'claims') {
    router.push('/claims')
  } else if (command === 'feedback') {
    router.push('/feedback')
  }"""
assert old4 in s, 'handleCommand tail not found'
s = s.replace(old4, new4, 1)

io.open(p, 'w', encoding='utf-8', newline='').write(s)
print('patched LayoutView.vue')
