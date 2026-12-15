<template>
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
