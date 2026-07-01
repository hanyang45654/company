/**
 * 全局应用状态 — 暗色模式 / 大屏模式
 */
import { reactive, watch } from "vue"

const state = reactive({
  isDark: localStorage.getItem("darkMode") === "true",
  isFullscreen: false,
})

watch(() => state.isDark, (v) => {
  localStorage.setItem("darkMode", v)
  document.documentElement.classList.toggle("dark", v)
})

// 初始化
if (state.isDark) {
  document.documentElement.classList.add("dark")
}

export function useAppStore() {
  function toggleDark() { state.isDark = !state.isDark }
  function toggleFullscreen() { state.isFullscreen = !state.isFullscreen }

  return { state, toggleDark, toggleFullscreen }
}
