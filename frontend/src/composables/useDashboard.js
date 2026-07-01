/**
 * 数据看板数据加载 — 并行拉取所有分析 API，返回响应式数据
 */
import { ref, onMounted } from "vue"
import { getAirportSummary } from "../api/modules/management.js"
import {
  getDelayRate, getAirlineRank, getPeakTimes,
  getDailyTrend, getScheduleStats, getPassengerFlow,
} from "../api/modules/analytics.js"

export function useDashboard() {
  const airports = ref([])
  const metrics = ref([])
  const delayStats = ref([])
  const airlineData = ref([])
  const peakData = ref([])
  const dailyTrend = ref([])
  const loaded = ref(false)

  async function load() {
    try {
      const results = await Promise.all([
        getAirportSummary(),
        getScheduleStats(),
        getDelayRate(),
        getPassengerFlow(),
        getAirlineRank({ by: "passengers", limit: 8 }),
        getPeakTimes(),
        getDailyTrend(),
      ])
      const [ap, sch, delay, flow, rank, peak, trend] = results
      airports.value = ap.data || []
      if (sch.data?.stats) metrics.value = sch.data.stats
      if (delay.data?.stats) delayStats.value = delay.data.stats
      if (flow.data?.stats) {} // passengerStats 按需使用
      if (rank.data) airlineData.value = rank.data
      if (peak.data) peakData.value = peak.data
      if (trend.data) dailyTrend.value = trend.data
      loaded.value = true
    } catch (e) {
      console.error("Dashboard load error:", e)
    }
  }

  onMounted(load)

  return { airports, metrics, delayStats, airlineData, peakData, dailyTrend, loaded, reload: load }
}
