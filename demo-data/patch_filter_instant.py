# -*- coding: utf-8 -*-
"""1) 工作台筛选下拉 change 即刷新  2) 请求错误提示去重+缩短  3) 路由切换顶部进度条"""
import io

ROOT = r"D:\codex\codex-data\schoollose\frontend\src"


def patch(path, pairs, inserts=None):
    raw = io.open(path, encoding='utf-8', newline='').read()
    crlf = '\r\n' in raw
    t = raw.replace('\r\n', '\n')
    for old, new in pairs:
        assert t.count(old) == 1, (path, old[:60], t.count(old))
        t = t.replace(old, new)
    for anchor, add in (inserts or []):
        assert t.count(anchor) == 1, (path, anchor[:60], t.count(anchor))
        t = t.replace(anchor, anchor + add)
    io.open(path, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)
    print('patched', path)


ADMIN = ROOT + r"\views\AdminView.vue"

patch(ADMIN, [
    ('<el-select v-model="reportFilter.status" placeholder="状态" clearable style="width: 140px; margin-right: 12px">',
     '<el-select v-model="reportFilter.status" placeholder="状态" clearable style="width: 140px; margin-right: 12px" @change="reloadReports">'),
    ('<el-select v-model="reportFilter.reportType" placeholder="类型" clearable style="width: 140px; margin-right: 12px">',
     '<el-select v-model="reportFilter.reportType" placeholder="类型" clearable style="width: 140px; margin-right: 12px" @change="reloadReports">'),
    ('<el-select v-model="disputeFilter.status" placeholder="状态" clearable style="width: 140px; margin-right: 12px">',
     '<el-select v-model="disputeFilter.status" placeholder="状态" clearable style="width: 140px; margin-right: 12px" @change="reloadDisputes">'),
    ('<el-select v-model="disputeFilter.disputeType" placeholder="类型" clearable style="width: 160px; margin-right: 12px">',
     '<el-select v-model="disputeFilter.disputeType" placeholder="类型" clearable style="width: 160px; margin-right: 12px" @change="reloadDisputes">'),
    ('<el-select v-model="cameraFilter.status" clearable placeholder="全部状态" style="width: 150px">',
     '<el-select v-model="cameraFilter.status" clearable placeholder="全部状态" style="width: 150px" @change="reloadCameraLogs">'),
    ('<el-select v-model="cameraFilter.dropPointId" clearable placeholder="全部投放点" style="width: 200px">',
     '<el-select v-model="cameraFilter.dropPointId" clearable placeholder="全部投放点" style="width: 200px" @change="reloadCameraLogs">'),
], [
    ('const reportPage = ref(1)',
     '\nconst reloadReports = () => {\n  reportPage.value = 1\n  loadReports()\n}\n'),
    ('const disputePage = ref(1)',
     '\nconst reloadDisputes = () => {\n  disputePage.value = 1\n  loadAdminDisputes()\n}\n'),
    ('const cameraPage = ref(1)',
     '\nconst reloadCameraLogs = () => {\n  cameraPage.value = 1\n  loadCameraLogs()\n}\n'),
])

REQ = ROOT + r"\utils\request.ts"
req_new = """import axios from 'axios'
import type { ApiResponse } from '@/types'
import { ElMessage } from 'element-plus'
import router from '@/router'

const request = axios.create({
  baseURL: '/api',
  timeout: 10000
})

// 错误提示：短时间内相同内容合并成一条，2 秒自动消失，不叠一屏
let authToastAt = 0
const toast = (message: string) => {
  ElMessage({ message, type: 'error', duration: 2000, grouping: true, showClose: true })
}
const toastAuth = () => {
  const now = Date.now()
  if (now - authToastAt < 3000) return
  authToastAt = now
  ElMessage({ message: '未登录或登录已过期', type: 'error', duration: 2000, grouping: true, showClose: true })
}

request.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

request.interceptors.response.use(
  (response): any => {
    const res: ApiResponse = response.data
    if (res.code === 200) {
      return res
    } else {
      toast(res.message || '请求失败')
      return Promise.reject(new Error(res.message || '请求失败'))
    }
  },
  (error) => {
    if (error.response) {
      const status = error.response.status
      const data = error.response.data

      if (status === 401) {
        toastAuth()
        localStorage.removeItem('token')
        localStorage.removeItem('user')
        router.push('/login')
      } else if (status === 403) {
        toast('权限不足')
      } else if (status === 404) {
        toast('请求的资源不存在')
      } else {
        toast(data?.message || '请求失败')
      }
    } else if (error.code === 'ECONNABORTED') {
      toast('响应超时，请稍后再试')
    } else {
      toast('网络错误，请检查网络连接')
    }
    return Promise.reject(error)
  }
)

export default request
"""
io.open(REQ, 'w', encoding='utf-8', newline='').write(req_new)
print('rewrote', REQ)

APP = ROOT + r"\App.vue"
app_new = """<template>
  <div class="app-shell">
    <div class="route-progress" :class="{ active: routeLoading }"></div>
    <router-view />
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import router from '@/router'

// 点击菜单立刻给出反馈：顶部细进度条，切完自动收起
const routeLoading = ref(false)
let hideTimer: number | undefined

router.beforeEach(() => {
  routeLoading.value = true
  if (hideTimer) window.clearTimeout(hideTimer)
})

router.afterEach(() => {
  if (hideTimer) window.clearTimeout(hideTimer)
  hideTimer = window.setTimeout(() => {
    routeLoading.value = false
  }, 200)
})
</script>

<style>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

html, body, #app {
  height: 100%;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
}

.app-shell {
  height: 100%;
}

.route-progress {
  position: fixed;
  top: 0;
  left: 0;
  z-index: 3000;
  height: 3px;
  width: 100%;
  background: linear-gradient(90deg, #26745c, #3fa884);
  transform: scaleX(0);
  transform-origin: left center;
  opacity: 0;
  pointer-events: none;
  transition: transform 0.25s ease-out, opacity 0.2s ease-out;
}

.route-progress.active {
  transform: scaleX(1);
  opacity: 1;
}
</style>
"""
io.open(APP, 'w', encoding='utf-8', newline='').write(app_new)
print('rewrote', APP)
