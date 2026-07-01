<template>
  <PieChart v-if="type === 'pie'" :labels="labels" :values="values" :height="height" />
  <LineChart v-else-if="type === 'line'" :labels="labels" :values="values" :height="height" :rotate="labels.length > 8 ? 25 : 0" />
  <BarChart v-else :labels="labels" :values="values" :height="height" :rotate="labels.length > 5 ? 20 : 0" />
</template>

<script setup>
/**
 * 自动图表 — 根据 chart_type 自动切换饼图/柱状图/折线图
 */
import PieChart from "./PieChart.vue"
import BarChart from "./BarChart.vue"
import LineChart from "./LineChart.vue"

defineProps({
  type: { type: String, default: "bar" },   // pie | bar | line
  labels: { type: Array, default: () => [] },
  values: { type: Array, default: () => [] },
  height: { type: String, default: "260px" },
})
</script>
