<template>
  <div class="metric-card">
    <div class="metric-glow"></div>
    <div class="metric-value">{{ value }}</div>
    <div class="metric-label">{{ label }}</div>
  </div>
</template>

<script setup>
defineProps({
  value: { type: [String, Number], default: "—" },
  label: { type: String, default: "" },
})
</script>

<style scoped>
.metric-card {
  position:relative; overflow:hidden;
  text-align:center; padding:20px 12px; border-radius:12px;
  background:linear-gradient(135deg, rgba(22,93,255,.06), rgba(114,46,209,.04));
  border:1px solid rgba(22,93,255,.08);
  transition:all .3s; cursor:default;
}
.metric-card:hover { transform:translateY(-3px); box-shadow:0 8px 24px rgba(22,93,255,.12); }
.metric-glow {
  position:absolute; top:-50%; right:-50%; width:100%; height:100%;
  background:radial-gradient(circle,rgba(22,93,255,.06) 0%,transparent 70%);
  pointer-events:none;
}
.metric-value { font-size:24px; font-weight:700; color:#165dff; line-height:1.2; position:relative; }
.dark-mode .metric-value { color:#409eff; }
.metric-label { font-size:12px; color:var(--text-tertiary); margin-top:6px; position:relative; }
</style>
