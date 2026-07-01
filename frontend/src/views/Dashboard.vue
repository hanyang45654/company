<template>
  <div class="dashboard" :class="{ 'fs-mode': state.isFullscreen }">
    <div class="page-heading">
      <div>
        <h2 class="page-title">数据看板</h2>
        <p class="page-desc">机场运营数据实时总览</p>
      </div>
      <div class="header-actions">
        <span class="live-badge">
          <span class="live-dot" />
          {{ now }}
        </span>
      </div>
    </div>

    <!-- 机场卡片 -->
    <el-row :gutter="18" style="margin-bottom:20px">
      <el-col v-for="ap in airports" :key="ap.code" :xs="24" :sm="8">
        <AirportCard :airport="ap" />
      </el-col>
    </el-row>

    <!-- 核心指标 -->
    <el-card shadow="never" class="data-card" style="margin-bottom:20px">
      <template #header>
        <div class="card-title-row">
          <el-icon :size="16" color="#165dff"><DataAnalysis /></el-icon>
          <span>核心运营指标</span>
        </div>
      </template>
      <div v-if="metrics.length" class="metrics-grid">
        <MetricCard v-for="m in metrics" :key="m.label" :value="m.value" :label="m.label" />
      </div>
      <SkeletonLine v-else :rows="1" />
    </el-card>

    <!-- 图表行 1: 延误 + 航司排名 -->
    <el-row :gutter="18" style="margin-bottom:20px">
      <el-col :xs="24" :lg="12" style="margin-bottom:18px">
        <el-card shadow="never" class="data-card h-full">
          <template #header>
            <div class="card-title-row">
              <el-icon :size="16" color="#e6a23c"><Warning /></el-icon>
              <span>航班延误率分析</span>
            </div>
          </template>
          <div v-if="delayStats.length" class="chart-card-body">
            <PieChart :labels="delayLabels" :values="delayValues" height="260px" />
            <div class="stats-list">
              <div v-for="s in delayStats" :key="s.label" class="stat-row">
                <span class="stat-label">{{ s.label }}</span>
                <span class="stat-val">{{ s.value }}</span>
              </div>
            </div>
          </div>
          <SkeletonLine v-else :rows="4" />
        </el-card>
      </el-col>
      <el-col :xs="24" :lg="12" style="margin-bottom:18px">
        <el-card shadow="never" class="data-card h-full">
          <template #header>
            <div class="card-title-row">
              <el-icon :size="16" color="#67c23a"><TrendCharts /></el-icon>
              <span>航空公司旅客量 TOP8</span>
            </div>
          </template>
          <BarChart v-if="airlineData.length"
            :labels="airlineLabels" :values="airlineValues" height="280px"
            :rotate="5"
          />
          <SkeletonLine v-else :rows="4" />
        </el-card>
      </el-col>
    </el-row>

    <!-- 图表行 2: 高峰 + 趋势 -->
    <el-row :gutter="18">
      <el-col :xs="24" :lg="12" style="margin-bottom:18px">
        <el-card shadow="never" class="data-card h-full">
          <template #header>
            <div class="card-title-row">
              <el-icon :size="16" color="#b37feb"><Clock /></el-icon>
              <span>航班高峰时段分布</span>
            </div>
          </template>
          <BarChart v-if="peakData.length"
            :labels="peakLabels" :values="peakValues" height="240px"
          />
          <SkeletonLine v-else :rows="4" />
        </el-card>
      </el-col>
      <el-col :xs="24" :lg="12" style="margin-bottom:18px">
        <el-card shadow="never" class="data-card h-full">
          <template #header>
            <div class="card-title-row">
              <el-icon :size="16" color="#409eff"><DataLine /></el-icon>
              <span>每日旅客量趋势</span>
            </div>
          </template>
          <LineChart v-if="dailyTrend.length"
            :labels="trendLabels" :values="trendValues" height="240px"
            :rotate="trendLabels.length > 15 ? 25 : 0"
          />
          <SkeletonLine v-else :rows="4" />
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, computed, onUnmounted } from "vue"
import AirportCard from "../components/cards/AirportCard.vue"
import MetricCard from "../components/cards/MetricCard.vue"
import PieChart from "../components/charts/PieChart.vue"
import BarChart from "../components/charts/BarChart.vue"
import LineChart from "../components/charts/LineChart.vue"
import SkeletonLine from "../components/feedback/SkeletonLine.vue"
import { useDashboard } from "../composables/useDashboard.js"
import { useAppStore } from "../stores/app.js"
import { formatNumber, nowString, formatShortDate } from "../utils/format.js"

const { state } = useAppStore()
const { airports, metrics, delayStats, airlineData, peakData, dailyTrend, loaded } = useDashboard()

const now = ref(nowString())
const timer = setInterval(() => { now.value = nowString() }, 60000)
onUnmounted(() => clearInterval(timer))

// ─── computed chart data ───
const delayLabels = computed(() => ["正常", "延误", "取消"])
const delayValues = computed(() => {
  const find = (label) => {
    const s = delayStats.value.find(x => x.label.includes(label))
    if (!s) return 0
    const m = String(s.value).match(/^[\d,.]+/)
    return m ? parseFloat(m[0].replace(/,/g, "")) : 0
  }
  return [find("正常"), find("延误"), find("取消")]
})

const airlineLabels = computed(() =>
  airlineData.value.slice(0, 8).map(r => r.airline_name || r.carrier || "未知"))
const airlineValues = computed(() =>
  airlineData.value.slice(0, 8).map(r => r.total_passengers || 0))

const peakLabels = computed(() =>
  peakData.value.map(r => (r.time_slot || "").replace(/^\d{2}-\d{2}\s/, "")))
const peakValues = computed(() =>
  peakData.value.map(r => r.flight_count || 0))

const trendLabels = computed(() => dailyTrend.value.map(r => formatShortDate(r.flight_date)))
const trendValues = computed(() => dailyTrend.value.map(r => r.total_pax || 0))
</script>

<style scoped>
.dashboard { max-width:1400px; }
.dashboard.fs-mode { max-width:100%; }

.page-heading { display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:20px; }
.page-title { font-size:22px; font-weight:700; color:var(--text-primary); letter-spacing:-.3px; }
.page-desc { font-size:13px; color:var(--text-tertiary); margin-top:2px; }
.header-actions { display:flex; align-items:center; gap:10px; }
.live-badge {
  font-size:12px; color:var(--text-tertiary); display:flex; align-items:center; gap:6px;
  padding:4px 14px; border-radius:8px; background:var(--glass-bg);
  backdrop-filter:blur(8px); border:1px solid var(--border-color);
}
.live-dot { width:6px; height:6px; border-radius:50%; background:#67c23a; animation:live-pulse 1.5s ease-in-out infinite; }
@keyframes live-pulse { 0%,100%{opacity:1;box-shadow:0 0 0 0 rgba(103,194,58,.4)} 50%{opacity:.6;box-shadow:0 0 0 4px rgba(103,194,58,0)} }

.data-card {}
.h-full { height:100%; }
.card-title-row { display:flex; align-items:center; gap:8px; }

.metrics-grid { display:grid; grid-template-columns:repeat(auto-fill, minmax(160px,1fr)); gap:14px; }

.chart-card-body { padding:0; }
.stats-list { display:flex; flex-direction:column; gap:2px; margin-top:10px; }
.stat-row { display:flex; justify-content:space-between; padding:4px 0; border-bottom:1px solid var(--border-color); }
.stat-label { font-size:12px; color:var(--text-secondary); }
.stat-val { font-size:13px; font-weight:600; color:var(--text-primary); }

/* ─── 大屏模式 ─── */
.fs-mode .page-title { font-size:28px; }
.fs-mode .metric-value { font-size:32px; }
</style>
