/**
 * ECharts 配置工厂函数
 * 每个函数接收 { labels, values, colors }，返回 ECharts option 对象
 */
import * as echarts from "echarts"

const DEFAULT_COLORS = ["#409eff","#67c23a","#e6a23c","#f56c6c","#909399","#b37feb","#5cdbd3","#ff85c0","#36cfc9","#597ef7"]

// ─── 通用 tooltip ───
function tooltip(extra = {}) {
  return {
    backgroundColor: "rgba(255,255,255,.92)",
    borderColor: "transparent",
    borderRadius: 8,
    padding: [8, 14],
    textStyle: { fontSize: 12 },
    ...extra,
  }
}

// ─── 饼图 ───
export function pieOption({ labels, values, colors = DEFAULT_COLORS, donut = false }) {
  const total = values.reduce((a, b) => a + b, 0)
  return {
    color: colors,
    tooltip: tooltip({
      trigger: "item",
      formatter: (p) => `${p.name}: ${Math.round(p.value).toLocaleString()} (${p.percent}%)`,
    }),
    legend: {
      bottom: 0,
      type: "scroll",
      textStyle: { fontSize: 11, color: "#86909c" },
      pageIconSize: 8,
    },
    series: [{
      type: "pie",
      radius: donut ? ["42%", "68%"] : ["0%", "68%"],
      center: ["50%", "48%"],
      avoidLabelOverlap: true,
      data: labels.map((l, i) => ({ name: l || "(空)", value: Math.max(values[i] || 0, 0) })),
      label: {
        show: total > 0,
        formatter: (p) => p.percent > 3 ? `${p.name}\n${p.percent.toFixed(1)}%` : "",
        fontSize: 11,
        lineHeight: 16,
      },
      emphasis: { label: { fontSize: 13, fontWeight: "bold" }, scaleSize: 6 },
      itemStyle: { borderRadius: 2 },
      animationDuration: 800,
      animationEasing: "cubicOut",
      animationDelay: (i) => i * 80,
    }],
  }
}

// ─── 柱状图 ───
export function barOption({ labels, values, colors = DEFAULT_COLORS, rotate = 0 }) {
  return {
    tooltip: tooltip({ trigger: "axis", axisPointer: { type: "shadow" } }),
    grid: { left: 14, right: 14, bottom: 22, top: 10, containLabel: true },
    xAxis: {
      type: "category",
      data: labels,
      axisLine: { show: false },
      axisLabel: { rotate, fontSize: 10, color: "#86909c" },
      axisTick: { show: false },
    },
    yAxis: {
      type: "value",
      splitLine: { lineStyle: { color: "#f0f0f0", type: "dashed" } },
      axisLabel: {
        fontSize: 10, color: "#86909c",
        formatter: (v) => v >= 10000 ? (v / 10000).toFixed(1) + "w" : v,
      },
      axisLine: { show: false },
      axisTick: { show: false },
    },
    series: [{
      type: "bar",
      data: values,
      barMaxWidth: 36,
      itemStyle: {
        color: (p) => {
          const c = colors[p.dataIndex % colors.length]
          return new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: c },
            { offset: 1, color: c + "66" },
          ])
        },
        borderRadius: [4, 4, 0, 0],
      },
      animationDuration: 600,
      animationEasing: "cubicOut",
      animationDelay: (i) => i * 60,
    }],
  }
}

// ─── 折线图 ───
export function lineOption({ labels, values, rotate = 0, areaColor }) {
  const area = areaColor || "#409eff"
  return {
    tooltip: tooltip({ trigger: "axis" }),
    grid: { left: 14, right: 14, bottom: 22, top: 12, containLabel: true },
    xAxis: {
      type: "category",
      data: labels,
      axisLine: { lineStyle: { color: "#e8eaec" } },
      axisLabel: { rotate, fontSize: 10, color: "#86909c" },
      axisTick: { show: false },
    },
    yAxis: {
      type: "value",
      splitLine: { lineStyle: { color: "#f0f0f0", type: "dashed" } },
      axisLabel: {
        fontSize: 10, color: "#86909c",
        formatter: (v) => v >= 10000 ? (v / 10000).toFixed(1) + "w" : v,
      },
      axisLine: { show: false },
      axisTick: { show: false },
    },
    series: [{
      type: "line",
      data: values,
      smooth: true,
      symbol: "circle",
      symbolSize: 5,
      lineStyle: { width: 2, color: area },
      itemStyle: { color: area },
      areaStyle: {
        color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
          { offset: 0, color: area + "40" },
          { offset: 1, color: area + "05" },
        ]),
      },
      animationDuration: 1000,
      animationEasing: "cubicOut",
    }],
  }
}

// ─── 根据 chartType 自动选择 ───
export function autoOption(type, params) {
  switch (type) {
    case "pie":  return pieOption(params)
    case "bar":  return barOption(params)
    case "line": return lineOption(params)
    default:     return barOption(params)
  }
}
