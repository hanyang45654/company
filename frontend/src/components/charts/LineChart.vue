<template>
  <BaseChart :option="option" :height="height" />
</template>

<script setup>
import { computed } from "vue"
import BaseChart from "./BaseChart.vue"
import { lineOption } from "../../utils/chart-options.js"

const props = defineProps({
  labels: { type: Array, default: () => [] },
  values: { type: Array, default: () => [] },
  height: { type: String, default: "260px" },
  rotate: { type: Number, default: 0 },
})

const option = computed(() => {
  if (!props.labels.length || !props.values.length) return {}
  return lineOption({ labels: props.labels, values: props.values, rotate: props.rotate })
})
</script>
