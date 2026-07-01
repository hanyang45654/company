/**
 * ECharts 核心封装 — 完全避免 ResizeObserver
 *
 * 用 window.resize + debounce 替代 ResizeObserver，从根本上杜绝
 * "ResizeObserver loop completed with undelivered notifications" 警告。
 */
import { ref, onUnmounted, nextTick } from "vue"
import * as echarts from "echarts"

export function useChart() {
  const chartRef = ref(null)
  let instance = null
  let resizeTimer = null

  function init(dom) {
    if (!dom) return null
    dispose()
    instance = echarts.init(dom, null, { renderer: "canvas" })
    return instance
  }

  function setOption(opt) {
    if (!instance) return
    instance.setOption(opt, true)
    instance.resize()
  }

  function resize() {
    // debounce — 80ms 内多次触发只执行最后一次
    clearTimeout(resizeTimer)
    resizeTimer = setTimeout(() => {
      instance?.resize()
    }, 80)
  }

  function dispose() {
    clearTimeout(resizeTimer)
    if (instance) {
      instance.dispose()
      instance = null
    }
  }

  // 注册 window resize（组件卸载时清理）
  window.addEventListener("resize", resize)

  onUnmounted(() => {
    window.removeEventListener("resize", resize)
    dispose()
  })

  return { chartRef, init, setOption, resize, dispose }
}
