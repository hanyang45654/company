<template>
  <div class="base-chart-wrap" :style="{ height }">
    <div ref="elRef" class="base-chart-canvas"></div>
  </div>
</template>

<script setup>
/**
 * 图表基组件 — 封装 ECharts 完整生命周期
 *
 * 关键设计：用 window resize 事件 + debounce，完全避免 ResizeObserver。
 * 图表适配在用户拖拽浏览器窗口时触发，不会形成循环。
 */
import { ref, watch, onMounted, nextTick } from "vue"
import { useChart } from "../../composables/useChart.js"

const props = defineProps({
  option: { type: Object, default: () => ({}) },
  height: { type: String, default: "300px" },
})

const elRef = ref(null)
const { init, setOption, dispose } = useChart()

function render() {
  if (!elRef.value) return
  const keys = Object.keys(props.option)
  if (keys.length === 0) return
  // 没有 series 或 series 为空则不渲染
  const series = props.option.series
  if (!series || (Array.isArray(series) && series.length === 0)) return

  init(elRef.value)
  setOption(props.option)
}

watch(() => props.option, () => nextTick(render), { deep: true })
onMounted(() => nextTick(render))
</script>

<style scoped>
.base-chart-wrap { width: 100%; }
.base-chart-canvas { width: 100%; height: 100%; }
</style>
