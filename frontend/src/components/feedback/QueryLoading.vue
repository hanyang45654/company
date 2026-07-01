<template>
  <div class="loading-row">
    <div class="loading-dots">
      <span class="ld" /><span class="ld" /><span class="ld" />
    </div>
    <span class="loading-txt">AI 分析中...</span>
  </div>
</template>

<style scoped>
.loading-row { display:flex; align-items:center; gap:10px; padding:8px 0 8px 44px; }
.loading-dots { display:flex; gap:3px; padding:10px 14px; background:var(--glass-bg); backdrop-filter:blur(8px); border-radius:14px; border:1px solid var(--border-color); }
.ld { width:6px; height:6px; border-radius:50%; background:var(--text-quaternary); animation:ld 1s ease-in-out infinite; }
.ld:nth-child(2){animation-delay:.15s}
.ld:nth-child(3){animation-delay:.3s}
@keyframes ld { 0%,100%{transform:translateY(0)} 50%{transform:translateY(-5px)} }
.loading-txt { font-size:13px; color:var(--text-tertiary); }
</style>
