<template>
  <div class="aside-inner">
    <div class="app-logo">
      <div class="logo-icon">
        <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <path d="M22 2L11 13"/><path d="M22 2l-7 20-4-9-9-4 20-7z"/>
        </svg>
      </div>
      <div class="logo-text">
        <span class="logo-main">智能问数系统</span>
        <span class="logo-sub">AI-Powered Analytics</span>
      </div>
    </div>

    <el-menu :default-active="route.path" router class="side-menu">
      <el-menu-item index="/dashboard">
        <el-icon><DataBoard /></el-icon>
        <span>数据看板</span>
      </el-menu-item>
      <el-menu-item index="/query">
        <el-icon><ChatDotSquare /></el-icon>
        <span>智能问数</span>
      </el-menu-item>
      <el-menu-item index="/data">
        <el-icon><FolderOpened /></el-icon>
        <span>数据管理</span>
      </el-menu-item>
    </el-menu>

    <div class="aside-footer">
      <div class="theme-toggle" @click="toggleDark">
        <svg v-if="isDark" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 12.79A9 9 0 1111.21 3 7 7 0 0021 12.79z"/></svg>
        <svg v-else width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="5"/><line x1="12" y1="1" x2="12" y2="3"/><line x1="12" y1="21" x2="12" y2="23"/><line x1="4.22" y1="4.22" x2="5.64" y2="5.64"/><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"/><line x1="1" y1="12" x2="3" y2="12"/><line x1="21" y1="12" x2="23" y2="12"/><line x1="4.22" y1="19.78" x2="5.64" y2="18.36"/><line x1="18.36" y1="5.64" x2="19.78" y2="4.22"/></svg>
        <span>{{ isDark ? '暗色' : '亮色' }}</span>
      </div>
      <div class="version-tag">v2.0</div>
    </div>
  </div>
</template>

<script setup>
import { useRoute } from "vue-router"
import { useDarkMode } from "../../composables/useDarkMode.js"

const route = useRoute()
const { isDark, toggleDark } = useDarkMode()
</script>

<style scoped>
.aside-inner {
  position: fixed; top: 0; left: 0; width: 230px; height: 100vh;
  background: linear-gradient(180deg, #0a1628 0%, #111d35 50%, #0d1433 100%);
  border-right: 1px solid rgba(255,255,255,.06);
  display: flex; flex-direction: column;
  box-shadow: 4px 0 24px rgba(0,0,0,.15);
}
.app-logo {
  height: 60px; display: flex; align-items: center; gap: 12px;
  padding: 0 20px; flex-shrink: 0;
  border-bottom: 1px solid rgba(255,255,255,.06);
}
.logo-icon {
  width: 36px; height: 36px; border-radius: 10px; flex-shrink: 0;
  display: flex; align-items: center; justify-content: center;
  background: linear-gradient(135deg, #165dff, #722ed1);
  color: #fff; box-shadow: 0 4px 12px rgba(22,93,255,.3);
}
.logo-text { display: flex; flex-direction: column; }
.logo-main { font-size: 14px; font-weight: 700; color: #fff; letter-spacing: .3px; line-height: 1.3; }
.logo-sub { font-size: 10px; color: rgba(255,255,255,.35); letter-spacing: .5px; }

.side-menu {
  flex: 1; padding: 12px 10px; border: none !important;
  background: transparent !important;
}
.side-menu .el-menu-item {
  height: 44px; line-height: 44px; border-radius: 10px; margin-bottom: 2px;
  color: rgba(255,255,255,.55) !important;
  font-size: 13px; padding: 0 12px !important; transition: all .25s;
}
.side-menu .el-menu-item .el-icon { color: rgba(255,255,255,.4); font-size: 18px; }
.side-menu .el-menu-item:hover {
  background: rgba(255,255,255,.06) !important;
  color: rgba(255,255,255,.8) !important;
}
.side-menu .el-menu-item.is-active {
  background: linear-gradient(135deg, rgba(22,93,255,.25), rgba(114,46,209,.15)) !important;
  color: #fff !important;
}

.aside-footer {
  padding: 14px 16px; border-top: 1px solid rgba(255,255,255,.06);
  display: flex; align-items: center; justify-content: space-between;
}
.theme-toggle {
  display: flex; align-items: center; gap: 6px;
  color: rgba(255,255,255,.35); font-size: 11px; cursor: pointer;
  padding: 4px 8px; border-radius: 6px; transition: all .2s;
}
.theme-toggle:hover { background: rgba(255,255,255,.06); color: rgba(255,255,255,.7); }
.version-tag { font-size: 10px; color: rgba(255,255,255,.2); padding: 2px 8px; border-radius: 4px; background: rgba(255,255,255,.04); }
</style>
