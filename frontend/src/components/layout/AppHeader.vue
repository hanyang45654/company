<template>
  <el-header class="app-header" height="56px">
    <div class="header-left">
      <el-breadcrumb>
        <el-breadcrumb-item to="/">首页</el-breadcrumb-item>
        <el-breadcrumb-item>{{ route.meta?.title }}</el-breadcrumb-item>
      </el-breadcrumb>
    </div>
    <div class="header-right">
      <button class="fs-btn" @click="toggleFullscreen" :title="state.isFullscreen ? '退出大屏' : '大屏模式'">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <polyline v-if="!state.isFullscreen" points="15 3 21 3 21 9"/><polyline v-if="!state.isFullscreen" points="9 21 3 21 3 15"/>
          <polyline v-if="state.isFullscreen" points="4 8 4 3 9 3"/><polyline v-if="state.isFullscreen" points="20 16 20 21 15 21"/>
          <line v-if="!state.isFullscreen" x1="21" y1="3" x2="14" y2="10"/><line v-if="!state.isFullscreen" x1="3" y1="21" x2="10" y2="14"/>
          <line v-if="state.isFullscreen" x1="3" y1="3" x2="10" y2="10"/><line v-if="state.isFullscreen" x1="21" y1="21" x2="14" y2="14"/>
        </svg>
      </button>
      <span class="header-badge">在线</span>
    </div>
  </el-header>
</template>

<script setup>
import { useRoute } from "vue-router"
import { useAppStore } from "../../stores/app.js"

const route = useRoute()
const { state, toggleFullscreen } = useAppStore()
</script>

<style scoped>
.app-header {
  display: flex; align-items: center; justify-content: space-between;
  background: transparent !important; border-bottom: 1px solid var(--border-color);
  padding: 0 28px; height: 56px !important; backdrop-filter: blur(12px);
  position: sticky; top: 0; z-index: 5;
}
.header-left { display: flex; align-items: center; }
.header-right { display: flex; align-items: center; gap: 12px; }
.fs-btn {
  width: 32px; height: 32px; border-radius: 8px; border: 1px solid var(--border-color);
  background: transparent; color: var(--text-tertiary); cursor: pointer;
  display: flex; align-items: center; justify-content: center; transition: all .2s;
}
.fs-btn:hover { border-color: #165dff; color: #165dff; background: rgba(22,93,255,.06); }
.header-badge {
  font-size: 11px; padding: 2px 12px; border-radius: 20px;
  background: rgba(103,194,58,.12); color: #67c23a; border: 1px solid rgba(103,194,58,.2);
  font-weight: 500; letter-spacing: .3px;
}
</style>
