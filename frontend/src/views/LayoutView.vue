<template>
  <el-container class="layout-container">
    <el-header class="layout-header">
      <div class="header-content">
        <div class="logo">
          <el-icon><Postcard /></el-icon>
          <span>拾回<span class="logo-subtitle">校园失物招领</span></span>
        </div>
        <el-menu
          mode="horizontal"
          :default-active="activeMenu"
          :ellipsis="false"
          class="header-menu"
          router
        >
          <el-menu-item index="/home">首页</el-menu-item>
          <el-menu-item index="/items">失物招领</el-menu-item>
          <el-menu-item index="/notices">寻物启事</el-menu-item>
          <el-menu-item index="/claims" v-if="userStore.isLoggedIn && !userStore.isAdmin && !userStore.isPointAdmin">认领管理</el-menu-item>
          <el-menu-item index="/feedback" v-if="userStore.isLoggedIn && !userStore.isAdmin && !userStore.isPointAdmin">反馈中心</el-menu-item>
          <el-menu-item index="/point-admin" v-if="userStore.isPointAdmin || userStore.isAdmin">
            点位工作台<span class="admin-badge" v-if="userStore.isAdmin">管</span>
          </el-menu-item>
          <el-menu-item index="/admin" v-if="userStore.isAdmin">
            管理工作台<span class="admin-badge">系统</span>
          </el-menu-item>
          <el-menu-item index="/messages" v-if="userStore.isLoggedIn" class="menu-messages">
            消息中心<span class="msg-menu-badge" v-if="unreadCount > 0">{{ unreadCount }}</span>
          </el-menu-item>
        </el-menu>
        <div class="header-right">
          <span class="build-tag" title="看到这个标记说明加载的是最新构建">新版 v2</span>
          <template v-if="userStore.isLoggedIn">
            <el-badge :value="unreadCount" :max="99" :hidden="unreadCount === 0" class="msg-bell">
              <el-icon :size="19" @click="$router.push('/messages')"><Bell /></el-icon>
            </el-badge>
            <el-dropdown @command="handleCommand">
              <span class="user-info">
                <el-icon><User /></el-icon>
                {{ userStore.userInfo?.realName }}
                <el-icon class="el-icon--right"><ArrowDown /></el-icon>
              </span>
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item command="profile">个人中心</el-dropdown-item>
                  <el-dropdown-item v-if="userStore.isAdmin || userStore.isPointAdmin" command="archive">留档区</el-dropdown-item>
                  <el-dropdown-item command="logout" divided>退出登录</el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
          </template>
          <template v-else>
            <el-button type="primary" @click="$router.push('/login')">登录</el-button>
            <el-button @click="$router.push('/register')">注册</el-button>
          </template>
        </div>
      </div>
    </el-header>
    <el-main class="layout-main">
      <router-view />
    </el-main>
    <el-footer class="layout-footer">
      <p>拾回 · 校园失物招领与诚信同行</p>
    </el-footer>
  </el-container>
</template>

<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useUserStore } from '@/stores/user'
import { authApi, messageApi } from '@/api'

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()

const activeMenu = computed(() => route.path)

// 站内消息未读角标
const unreadCount = ref(0)
let unreadTimer: number | undefined

const refreshUnread = async () => {
  if (!userStore.isLoggedIn) {
    unreadCount.value = 0
    return
  }
  try {
    const res = await messageApi.unreadCount()
    unreadCount.value = Number(res.data?.count || 0)
  } catch (e) {
    // 静默失败：未登录或后端未就绪时不打扰用户
  }
}

// 空闲时预取常用页面的代码包：点菜单时不用等下载，切换几乎瞬时
const prefetchPages = () => {
  const jobs: Array<() => Promise<unknown>> = [
    () => import('@/views/ItemListView.vue'),
    () => import('@/views/LostNoticeListView.vue')
  ]
  if (userStore.isAdmin) {
    jobs.push(() => import('@/views/AdminView.vue'), () => import('@/views/PointAdminView.vue'))
  } else if (userStore.isPointAdmin) {
    jobs.push(() => import('@/views/PointAdminView.vue'))
  } else if (userStore.isLoggedIn) {
    jobs.push(() => import('@/views/FeedbackView.vue'), () => import('@/views/ClaimListView.vue'))
  }
  if (userStore.isLoggedIn) {
    jobs.push(() => import('@/views/MessageView.vue'))
  }
  const run = (i: number) => {
    if (i >= jobs.length) return
    try {
      jobs[i]().catch(() => {}).finally(() => window.setTimeout(() => run(i + 1), 150))
    } catch (e) {
      window.setTimeout(() => run(i + 1), 150)
    }
  }
  run(0)
}

const runWhenIdle = (cb: () => void) => {
  const w = window as any
  if (typeof w.requestIdleCallback === 'function') {
    w.requestIdleCallback(cb, { timeout: 1500 })
  } else {
    window.setTimeout(cb, 500)
  }
}

onMounted(() => {
  refreshUnread()
  unreadTimer = window.setInterval(refreshUnread, 60000)
  runWhenIdle(prefetchPages)
})

onUnmounted(() => {
  if (unreadTimer) window.clearInterval(unreadTimer)
})

const handleCommand = async (command: string) => {
  if (command === 'logout') {
    try {
      await ElMessageBox.confirm('确定要退出登录吗？', '提示', {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      })
    } catch {
      return
    }
    try {
      await authApi.logout()
    } catch (e) {
      console.warn('后端 logout 失败，继续本地退出:', e)
    }
    userStore.clearAuth()
    ElMessage.success('已退出登录')
    router.push('/login')
  } else if (command === 'profile') {
    router.push('/profile')
  } else if (command === 'archive') {
    router.push('/archive')
  }
}
</script>

<style scoped>
.layout-container {
  min-height: 100vh;
}

.layout-header {
  position: sticky;
  top: 0;
  z-index: 20;
  height: auto;
  background: rgb(255 255 255 / 96%);
  border-bottom: 1px solid #e4ebe6;
  padding: 0;
}

.header-content {
  display: flex;
  align-items: center;
  min-height: 66px;
  max-width: 1440px;
  margin: 0 auto;
  padding: 0 28px;
}

.logo {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 18px;
  font-weight: 700;
  color: #24664f;
  margin-right: 28px;
  white-space: nowrap;
}

.logo .el-icon {
  display: grid;
  place-items: center;
  width: 34px;
  height: 34px;
  background: #e9f2ec;
  font-size: 19px;
}

.logo-subtitle {
  margin-left: 8px;
  color: #829087;
  font-size: 11px;
  font-weight: 450;
}

.header-menu {
  flex: 1;
  min-width: 0;
  border-bottom: none;
}

.header-menu :deep(.el-menu-item) {
  padding: 0 13px;
  color: #5b6961;
  font-size: 13px;
}

.header-menu :deep(.menu-messages) {
  margin-left: 0;
}

.admin-badge {
  display: inline-block;
  margin-left: 4px;
  padding: 0 5px;
  font-size: 10px;
  line-height: 16px;
  color: #fff;
  background: #c0392b;
  border-radius: 3px;
  vertical-align: middle;
}

.header-menu :deep(.el-menu-item.is-active) {
  color: #26745c;
  border-bottom-width: 2px;
}

.msg-bell {
  cursor: pointer;
  color: #5b6961;
  padding: 0 10px;
  height: 40px;
  display: flex;
  align-items: center;
}

.msg-bell:hover {
  color: #26745c;
}

.msg-menu-badge {
  display: inline-block;
  margin-left: 4px;
  padding: 0 5px;
  font-size: 10px;
  line-height: 16px;
  color: #fff;
  background: #c0392b;
  border-radius: 3px;
  vertical-align: middle;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-left: 16px;
}

.user-info {
  display: flex;
  align-items: center;
  cursor: pointer;
  padding: 0 12px;
  height: 40px;
  border-radius: 3px;
  transition: background-color 0.3s;
}

.user-info:hover {
  background-color: #f5f7fa;
}

.user-info .el-icon {
  margin: 0 4px;
}

.layout-main {
  background: #f4f7f5;
  padding: 24px 28px;
  min-height: calc(100vh - 120px);
}

.layout-footer {
  min-height: 54px;
  background: #f4f7f5;
  text-align: center;
  color: #89958e;
  border-top: 1px solid #e4ebe6;
  font-size: 12px;
}

.build-tag {
  font-size: 12px;
  line-height: 1;
  color: #5f6b7d;
  background: #eef2f7;
  border: 1px solid #dde4ee;
  border-radius: 10px;
  padding: 5px 9px;
  margin-right: 12px;
  white-space: nowrap;
}

.layout-footer p {
  margin: 0;
}

/* 窄屏：菜单换行铺开，全部可见可点（原来横向滚动会把右侧菜单裁掉、点了没反应） */
@media (max-width: 1100px) {
  .header-content { flex-wrap: wrap; padding: 0 16px 6px; }
  .logo { min-height: 58px; }
  .header-right { margin-left: auto; }
  /* .header-menu 本身就是 el-menu 那个元素，wrap 要写在它自己身上（写后代选择器不生效） */
  .header-menu { order: 3; flex-basis: 100%; width: 100%; overflow: visible; border-bottom: none;
    height: auto; flex-wrap: wrap; }
  .header-menu :deep(.el-menu-item) { flex: 0 0 auto; }
  .header-menu :deep(.el-menu-item) { height: 42px; line-height: 42px; padding: 0 13px;
    font-size: 13px; border-bottom: 2px solid transparent; }
  .header-menu :deep(.el-menu-item.is-active) { border-bottom-color: #26745c; }

  .header-menu :deep(.el-menu--horizontal) { overflow: visible; }
}

@media (max-width: 640px) {
  .header-content { padding: 0 14px 6px; }
  .logo-subtitle { display: none; }
  .header-right { gap: 5px; }
  .layout-main { padding: 16px 14px; }
  .layout-footer { min-height: 46px; }
}
</style>
