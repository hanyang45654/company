<template>
  <div class="app-root" :class="{ 'dark-mode': state.isDark, 'fullscreen-mode': state.isFullscreen }">
    <div class="app-bg"></div>
    <div class="app-grid-bg"></div>

    <el-container class="app-container">
      <el-aside width="230px" class="app-aside">
        <AppSidebar />
      </el-aside>

      <el-container class="main-area">
        <AppHeader />
        <el-main class="app-main">
          <router-view v-slot="{ Component }">
            <transition name="page-fade" mode="out-in">
              <component :is="Component" />
            </transition>
          </router-view>
        </el-main>
      </el-container>
    </el-container>
  </div>
</template>

<script setup>
import { useAppStore } from "./stores/app.js"
import AppSidebar from "./components/layout/AppSidebar.vue"
import AppHeader from "./components/layout/AppHeader.vue"

const { state } = useAppStore()
</script>

<style>
/* ═══════════ Reset & Base ═══════════ */
* { margin: 0; padding: 0; box-sizing: border-box; }
html, body, #app { height: 100%; }
body {
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "PingFang SC", "Microsoft YaHei", sans-serif;
  -webkit-font-smoothing: antialiased;
}

/* ═══════════ Theme Variables ═══════════ */
.app-root {
  --bg-primary: #f0f2f5;
  --bg-card: #ffffff;
  --text-primary: #1d2129;
  --text-secondary: #4e5969;
  --text-tertiary: #86909c;
  --text-quaternary: #c0c4cc;
  --border-color: #e8eaec;
  --shadow-card: 0 1px 4px rgba(0,0,0,.04);
  --shadow-hover: 0 8px 28px rgba(0,0,0,.08);
  --glass-bg: rgba(255,255,255,.7);
  color: var(--text-primary);
}
.app-root.dark-mode {
  --bg-primary: #0a1628;
  --text-primary: rgba(255,255,255,.88);
  --text-secondary: rgba(255,255,255,.65);
  --text-tertiary: rgba(255,255,255,.45);
  --text-quaternary: rgba(255,255,255,.25);
  --border-color: rgba(255,255,255,.08);
  --shadow-card: 0 1px 4px rgba(0,0,0,.2);
  --shadow-hover: 0 8px 28px rgba(0,0,0,.3);
  --glass-bg: rgba(255,255,255,.04);
}

/* ═══════════ Background ═══════════ */
.app-root {
  position: relative; min-height: 100vh;
  background: var(--bg-primary);
  transition: background .3s, color .3s;
}
.app-bg {
  position: fixed; inset: 0; z-index: 0; pointer-events: none;
  background: radial-gradient(ellipse 80% 60% at 0% 20%, rgba(22,93,255,.08) 0%, transparent 60%),
              radial-gradient(ellipse 60% 50% at 100% 80%, rgba(114,46,209,.06) 0%, transparent 60%);
}
.dark-mode .app-bg {
  background: radial-gradient(ellipse 80% 60% at 0% 20%, rgba(22,93,255,.12) 0%, transparent 60%),
              radial-gradient(ellipse 60% 50% at 100% 80%, rgba(114,46,209,.10) 0%, transparent 60%);
}
.app-grid-bg {
  position: fixed; inset: 0; z-index: 0; pointer-events: none;
  background-image:
    linear-gradient(rgba(0,0,0,.03) 1px, transparent 1px),
    linear-gradient(90deg, rgba(0,0,0,.03) 1px, transparent 1px);
  background-size: 60px 60px;
}
.dark-mode .app-grid-bg {
  background-image:
    linear-gradient(rgba(255,255,255,.02) 1px, transparent 1px),
    linear-gradient(90deg, rgba(255,255,255,.02) 1px, transparent 1px);
}

/* ═══════════ Layout ═══════════ */
.app-container { height: 100vh; position: relative; z-index: 1; }
.app-aside { overflow: visible; position: relative; z-index: 10; background: transparent; }

.main-area { position: relative; z-index: 1; }
.app-main {
  padding: 24px 28px; overflow-y: auto; min-height: 0;
  background: transparent;
}

/* ═══════════ Page Transitions ═══════════ */
.page-fade-enter-active { animation: pageIn .35s ease; }
.page-fade-leave-active { animation: pageOut .25s ease; }
@keyframes pageIn {
  from { opacity: 0; transform: translateY(12px) scale(.98); }
  to { opacity: 1; transform: translateY(0) scale(1); }
}
@keyframes pageOut {
  from { opacity: 1; transform: translateY(0); }
  to { opacity: 0; transform: translateY(-8px); }
}

/* ═══════════ Global Element Plus Overrides ═══════════ */
.el-card {
  border-radius: 14px !important;
  border: 1px solid var(--border-color) !important;
  background: var(--glass-bg) !important;
  backdrop-filter: blur(16px);
  box-shadow: var(--shadow-card) !important;
  transition: all .3s cubic-bezier(.4,0,.2,1) !important;
}
.el-card:hover {
  box-shadow: var(--shadow-hover) !important;
  border-color: rgba(64,158,255,.15) !important;
}
.el-card__header {
  padding: 16px 20px !important; font-size: 14px; font-weight: 600;
  border-bottom: 1px solid var(--border-color) !important;
  color: var(--text-primary);
  background: transparent !important;
}
.el-table {
  --el-table-border-color: var(--border-color) !important;
  --el-table-text-color: var(--text-secondary) !important;
  --el-table-header-text-color: var(--text-primary) !important;
  --el-table-row-hover-bg-color: rgba(64,158,255,.04) !important;
  --el-table-bg-color: transparent !important;
  --el-table-tr-bg-color: transparent !important;
  border-radius: 8px; overflow: hidden;
}
.el-table th.el-table__cell { background: rgba(64,158,255,.04) !important; font-weight: 600; }
.dark-mode .el-table th.el-table__cell { background: rgba(255,255,255,.03) !important; }
.el-button--primary {
  --el-button-bg-color: #165dff !important;
  --el-button-border-color: #165dff !important;
  --el-button-hover-bg-color: #409eff !important;
  --el-button-active-bg-color: #0d4fcf !important;
  border-radius: 8px !important; font-weight: 500 !important;
}
.el-tag { border-radius: 8px !important; }

/* ═══════════ Big-Screen Mode ═══════════ */
.fullscreen-mode .app-aside { display: none; }
.fullscreen-mode .app-main { padding: 32px 40px; }
.fullscreen-mode { font-size: 15px; }
</style>
