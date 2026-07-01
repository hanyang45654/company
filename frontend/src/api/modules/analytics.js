/**
 * 数据分析 API
 */
import api from "../index.js"

export const getDelayRate = (params) => api.get("/analytics/delay-rate", { params })
export const getPassengerFlow = (params) => api.get("/analytics/passenger-flow", { params })
export const getAirlineRank = (params) => api.get("/analytics/airline-rank", { params })
export const getDailyTrend = (params) => api.get("/analytics/daily-trend", { params })
export const getPeakTimes = (params) => api.get("/analytics/peak-times", { params })
export const getScheduleStats = (params) => api.get("/schedule/stats", { params })
