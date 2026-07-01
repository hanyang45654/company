/**
 * 格式化工具函数
 */
export function formatNumber(n) {
  if (n == null) return "—"
  if (typeof n === "string") n = parseFloat(n)
  if (isNaN(n)) return "—"
  return n >= 10000 ? (n / 10000).toFixed(1) + "w" : n.toLocaleString()
}

export function formatPercent(n, decimals = 2) {
  if (n == null) return "—"
  if (typeof n === "string") n = parseFloat(n)
  if (isNaN(n)) return "—"
  return n.toFixed(decimals) + "%"
}

export function formatDate(d) {
  if (!d) return "—"
  return String(d).slice(0, 8)
}

export function formatShortDate(d) {
  if (!d) return "—"
  const s = String(d)
  return s.length >= 5 ? s.slice(-5) : s
}

export function nowString() {
  const d = new Date()
  return `${d.getFullYear()}/${String(d.getMonth()+1).padStart(2,"0")}/${String(d.getDate()).padStart(2,"0")} ${String(d.getHours()).padStart(2,"0")}:${String(d.getMinutes()).padStart(2,"0")}`
}

export function renderMarkdown(text) {
  return (text || "")
    .replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")
    .replace(/\n/g, "<br>")
}
