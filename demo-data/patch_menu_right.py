# -*- coding: utf-8 -*-
"""消息中心移到导航最右并靠右对齐"""
import io

p = r'D:\codex\codex-data\schoollose\frontend\src\views\LayoutView.vue'
s = io.open(p, encoding='utf-8').read()

# 1) 摘掉原位置的消息中心
old_block = """          <el-menu-item index="/messages" v-if="userStore.isLoggedIn">
            消息中心<span class="msg-menu-badge" v-if="unreadCount > 0">{{ unreadCount }}</span>
          </el-menu-item>


"""
assert old_block in s, 'messages block not found'
s = s.replace(old_block, '', 1)

# 2) 挂到管理工作台之后（导航最右）
anchor = """          <el-menu-item index="/admin" v-if="userStore.isAdmin">
            管理工作台<span class="admin-badge">系统</span>
          </el-menu-item>"""
new_anchor = anchor + """
          <el-menu-item index="/messages" v-if="userStore.isLoggedIn" class="menu-messages">
            消息中心<span class="msg-menu-badge" v-if="unreadCount > 0">{{ unreadCount }}</span>
          </el-menu-item>"""
assert anchor in s, 'admin menu item not found'
s = s.replace(anchor, new_anchor, 1)

# 3) 样式：把它推到导航条最右
old_css = """.header-menu :deep(.el-menu-item) {
  padding: 0 13px;
  color: #5b6961;
  font-size: 13px;
}"""
new_css = old_css + """

.header-menu :deep(.menu-messages) {
  margin-left: auto;
}"""
assert old_css in s, 'header-menu item css not found'
s = s.replace(old_css, new_css, 1)

io.open(p, 'w', encoding='utf-8', newline='').write(s)
print('messages menu moved to right edge')
