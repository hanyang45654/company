<template>
  <div class="ac-card" :class="'ac-' + (airport.code||'').toLowerCase()">
    <div class="ac-shine"></div>
    <div class="ac-top">
      <div class="ac-badge">{{ airport.code }}</div>
      <div class="ac-info">
        <div class="ac-name">{{ airport.name }}</div>
        <div class="ac-city">{{ airport.city }} · {{ airport.province }}</div>
      </div>
    </div>
    <div class="ac-stats">
      <div class="ac-block">
        <div class="ac-num">{{ fmt(airport.schedule_records) }}</div>
        <div class="ac-lbl">运控数据</div>
      </div>
      <div class="ac-div" />
      <div class="ac-block">
        <div class="ac-num">{{ fmt2(airport.dynamic_records) }}</div>
        <div class="ac-lbl">动态数据</div>
      </div>
      <div class="ac-div" />
      <div class="ac-block">
        <div class="ac-date" v-if="airport.schedule_date_range">{{ (airport.schedule_date_range.end||'').slice(0,8) }}</div>
        <div class="ac-date" v-else>—</div>
        <div class="ac-lbl">数据截至</div>
      </div>
    </div>
  </div>
</template>

<script setup>
defineProps({ airport: { type: Object, required: true } })
const fmt = (n) => (n ?? 0) >= 10000 ? ((n/10000).toFixed(1)+'w') : (n ?? 0).toLocaleString()
const fmt2 = (n) => (n ?? 0) ? ((n ?? 0).toLocaleString()) : '—'
</script>

<style scoped>
.ac-card {
  position:relative;overflow:hidden;
  padding:20px;border-radius:14px;
  background:var(--glass-bg);backdrop-filter:blur(12px);
  border:1px solid var(--border-color);
  transition:all .35s cubic-bezier(.4,0,.2,1);
  cursor:default;
}
.dark-mode .ac-card { background:rgba(255,255,255,.06); border-color:rgba(255,255,255,.06); }
.dark-mode .ac-name { color:rgba(255,255,255,.82); }
.dark-mode .ac-num,
.dark-mode .ac-date { color:rgba(255,255,255,.78); }
.ac-card:hover {
  transform:translateY(-4px);
  box-shadow:0 12px 36px rgba(0,0,0,.08);
  border-color:rgba(64,158,255,.15);
}
.ac-shine {
  position:absolute;top:-50%;left:-50%;width:200%;height:200%;
  background:radial-gradient(circle at 30% 20%,rgba(255,255,255,.04) 0%,transparent 60%);
  pointer-events:none;
}
.ac-card.ac-csx { border-left:3px solid #f56c6c; }
.ac-card.ac-dyg { border-left:3px solid #e6a23c; }
.ac-card.ac-hny { border-left:3px solid #409eff; }

.ac-top { display:flex;align-items:center;gap:12px;margin-bottom:14px;position:relative; }
.ac-badge {
  width:44px;height:44px;border-radius:12px;flex-shrink:0;
  display:flex;align-items:center;justify-content:center;
  font-size:14px;font-weight:700;letter-spacing:.5px;
}
.ac-csx .ac-badge { background:linear-gradient(135deg,rgba(245,108,108,.15),rgba(245,108,108,.05));color:#f56c6c; }
.ac-dyg .ac-badge { background:linear-gradient(135deg,rgba(230,162,60,.15),rgba(230,162,60,.05));color:#e6a23c; }
.ac-hny .ac-badge { background:linear-gradient(135deg,rgba(64,158,255,.15),rgba(64,158,255,.05)); color:#409eff; }

.ac-info { min-width:0; }
.ac-name { font-size:15px;font-weight:600;color:var(--text-primary);white-space:nowrap;overflow:hidden;text-overflow:ellipsis; }
.ac-city { font-size:11px;color:var(--text-tertiary);margin-top:2px; }

.ac-stats { display:flex;align-items:center;justify-content:space-between;position:relative; }
.ac-block { flex:1;text-align:center; }
.ac-num { font-size:18px;font-weight:700;color:var(--text-primary); }
.ac-date { font-size:13px;font-weight:600;color:var(--text-primary); }
.ac-lbl { font-size:11px;color:var(--text-tertiary);margin-top:2px; }
.ac-div { width:1px;height:28px;background:var(--border-color); }
</style>
