/**
 * 暗色模式组合函数 — 桥接 store，组件中便捷使用
 */
import { useAppStore } from "../stores/app.js"

export function useDarkMode() {
  const { state, toggleDark } = useAppStore()
  return { isDark: state.isDark, toggleDark }
}
