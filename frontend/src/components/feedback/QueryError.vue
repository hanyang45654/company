<template>
  <div class="error-banner" v-if="message">
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><line x1="15" y1="9" x2="9" y2="15"/><line x1="9" y1="9" x2="15" y2="15"/></svg>
    <span>{{ message }}</span>
    <button v-if="retryable" class="retry-btn" @click="$emit('retry')">重试</button>
  </div>
</template>

<script setup>
defineProps({
  message: { type: String, default: "" },
  retryable: { type: Boolean, default: false },
})
defineEmits(["retry"])
</script>

<style scoped>
.error-banner {
  display:flex; align-items:center; gap:8px; padding:10px 16px; margin:8px 0;
  border-radius:10px; background:rgba(245,108,108,.08); border:1px solid rgba(245,108,108,.15);
  color:#f56c6c; font-size:13px;
}
.retry-btn {
  margin-left:auto; border:none; background:rgba(245,108,108,.12); color:#f56c6c;
  padding:2px 12px; border-radius:6px; cursor:pointer; font-size:12px;
}
.retry-btn:hover { background:rgba(245,108,108,.2); }
</style>
