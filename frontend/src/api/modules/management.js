/**
 * 数据管理 API
 */
import api from "../index.js"

export const getAirportSummary = () => api.get("/management/airports")
export const getDataOverview = () => api.get("/management/data-overview")
export const getUploads = () => api.get("/management/uploads")
export const uploadFile = (file) => {
  const fd = new FormData()
  fd.append("file", file)
  return api.post("/management/upload", fd, { timeout: 120000 })
}
export const deleteAirportData = (code) =>
  api.delete(`/management/airport/${code}?confirm=true`)
