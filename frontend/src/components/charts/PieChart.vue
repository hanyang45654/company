<template>
  <BaseChart :option="option" :height="height" />
</template>

<script setup>
import { computed } from "vue"
import BaseChart from "./BaseChart.vue"
import { pieOption } from "../../utils/chart-options.js"

const props = defineProps({
  labels: { type: Array, default: () => [] },
  values: { type: Array, default: () => [] },
  height: { type: String, default: "260px" },
  donut: { type: Boolean, default: false },
})

const option = computed(() => {
  if (!props.labels.length || !props.values.length) return {}
  return pieOption({ labels: props.labels, values: props.values, donut: props.donut })
})
</script>
