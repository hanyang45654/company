<template>
  <BaseChart :option="option" :height="height" />
</template>

<script setup>
import { computed } from "vue"
import BaseChart from "./BaseChart.vue"
import { barOption } from "../../utils/chart-options.js"

const props = defineProps({
  labels: { type: Array, default: () => [] },
  values: { type: Array, default: () => [] },
  height: { type: String, default: "280px" },
  rotate: { type: Number, default: 0 },
})

const option = computed(() => {
  if (!props.labels.length || !props.values.length) return {}
  return barOption({ labels: props.labels, values: props.values, rotate: props.rotate })
})
</script>
