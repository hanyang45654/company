/**
 * 字典 API
 */
import api from "../index.js"

export const getAirports = (search) => api.get("/airports", { params: { search } })
export const getAirlines = (search) => api.get("/airlines", { params: { search } })
export const getDynamic = (params) => api.get("/dynamic", { params })
export const getDynamicStats = (params) => api.get("/dynamic/stats", { params })
export const getSchedule = (params) => api.get("/schedule", { params })
