import axios from "axios"
import { ElMessage } from "element-plus"

const api = axios.create({ baseURL: "/api", timeout: 30000 })

// 响应拦截器: 统一错误处理
api.interceptors.response.use(
  (res) => res,
  (err) => {
    const msg = err.response?.data?.detail || err.message || "网络请求失败"
    if (err.response?.status === 500) {
      ElMessage.error("服务器错误: " + msg)
    } else if (err.response?.status === 400) {
      ElMessage.warning(msg)
    } else if (!err.response) {
      ElMessage.error("网络连接失败，请确认后端服务已启动")
    }
    return Promise.reject(err)
  }
)

// 字典
export const getAirports = (search) => api.get("/airports", { params: { search } })
export const getAirlines = (search) => api.get("/airlines", { params: { search } })

// 运控数据
export const getSchedule = (params) => api.get("/schedule", { params })
export const getScheduleStats = (params) => api.get("/schedule/stats", { params })

// 动态数据
export const getDynamic = (params) => api.get("/dynamic", { params })
export const getDynamicStats = (params) => api.get("/dynamic/stats", { params })

// 分析
export const getDelayRate = (params) => api.get("/analytics/delay-rate", { params })
export const getPassengerFlow = (params) => api.get("/analytics/passenger-flow", { params })
export const getAirlineRank = (params) => api.get("/analytics/airline-rank", { params })
export const getDailyTrend = (params) => api.get("/analytics/daily-trend", { params })
export const getPeakTimes = (params) => api.get("/analytics/peak-times", { params })

// 问数
export const postQuery = (question, history = null) =>
  api.post("/query", { question, top_k: 10, history },
    { timeout: 60000 }
  )
export const getSchema = () => api.get("/query/schema")
export const getSemantic = (q) => api.get("/query/semantic", { params: { q } })
export const rebuildIndex = () => api.post("/query/rebuild-index")

// 数据管理
export const getAirportSummary = () => api.get("/management/airports")
export const getDataOverview = () => api.get("/management/data-overview")
export const uploadFile = (file) => {
  const fd = new FormData()
  fd.append("file", file)
  return api.post("/management/upload", fd, { timeout: 120000 })
}
export const getUploads = () => api.get("/management/uploads")
export const deleteAirportData = (code) =>
  api.delete(`/management/airport/${code}?confirm=true`)

export default api
