/**
 * 智能问数 API
 */
import api from "../index.js"

export const postQuery = (question, history = null) =>
  api.post("/query", { question, top_k: 10, history }, { timeout: 60000 })

export const getSchema = () => api.get("/query/schema")
export const getSemantic = (q) => api.get("/query/semantic", { params: { q } })
export const rebuildIndex = () => api.post("/query/rebuild-index")
