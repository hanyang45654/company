<template>
  <div class="skeleton-wrap">
    <div v-for="i in rows" :key="i" class="skeleton-line" :style="{ width: widths[(i - 1) % widths.length] }" />
  </div>
</template>

<script setup>
defineProps({ rows: { type: Number, default: 1 } })
const widths = ["100%", "86%", "72%", "92%", "65%"]
</script>

<style scoped>
.skeleton-wrap { padding:12px 0; display:flex; flex-direction:column; gap:12px; }
.skeleton-line {
  height:14px; border-radius:6px;
  background:linear-gradient(90deg, var(--border-color) 25%, rgba(64,158,255,.08) 50%, var(--border-color) 75%);
  background-size:200% 100%;
  animation:shimmer 1.6s ease-in-out infinite;
}
@keyframes shimmer {
  0% { background-position:200% 0; }
  100% { background-position:-200% 0; }
}
</style>
