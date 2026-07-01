/**
 * 智能问数状态机 — 管理一次 NL2SQL 查询的完整生命周期
 *
 * 状态流转: idle → loading → success / error
 *
 * 用法:
 *   const { state, ask } = useQuery()
 *   await ask("张家界有多少航班？")
 *   // state.loading / state.result / state.error
 */
import { reactive, ref } from "vue"
import { postQuery } from "../api/modules/query.js"

export function useQuery() {
  const loading = ref(false)
  const error = ref(null)
  const result = ref(null)       // { answer, sql, data, chart_type, chart_data }
  const messages = ref([])       // 完整消息历史

  async function ask(question, history = []) {
    if (!question.trim() || loading.value) return

    messages.value.push({ role: "user", content: question })
    loading.value = true
    error.value = null
    result.value = null

    try {
      const res = await postQuery(question, history.length ? history : buildContext())
      const d = res.data
      const msg = {
        role: "assistant",
        content: d.answer || "暂无回答",
        sql: d.sql || null,
        data: d.data || [],
        chart_type: d.chart_type || null,
        chart_data: d.chart_data || null,
        ttsPlaying: false,
      }
      messages.value.push(msg)
      result.value = msg
    } catch (e) {
      const errMsg = e.response?.data?.detail || e.message || "网络错误"
      error.value = errMsg
      messages.value.push({
        role: "assistant",
        content: "请求失败：" + errMsg,
        data: [],
        chart_data: null,
      })
    } finally {
      loading.value = false
    }
  }

  function buildContext() {
    return messages.value.slice(-10).map((m) => ({
      role: m.role,
      content: m.content,
    }))
  }

  function clearMessages() {
    messages.value = []
    error.value = null
    result.value = null
  }

  return { loading, error, result, messages, ask, clearMessages }
}
