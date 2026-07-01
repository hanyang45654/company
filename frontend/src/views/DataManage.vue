<template>
  <div class="data-page">
    <div class="page-heading">
      <div>
        <h2 class="page-title">数据管理</h2>
        <p class="page-desc">文件上传、导入与多机场数据管理</p>
      </div>
    </div>

    <el-row :gutter="18" style="margin-bottom:20px">
      <el-col :xs="24" :lg="10" style="margin-bottom:18px">
        <el-card shadow="never" class="data-card">
          <template #header>
            <div class="card-title-row">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#165dff" stroke-width="2"><path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>
              <span>上传数据文件</span>
            </div>
          </template>
          <el-upload drag action="/api/management/upload" :show-file-list="true" :on-success="onUploadSuccess" :on-error="onUploadError" accept=".dbf,.xlsx,.xls,.csv" class="upload-area">
            <div class="upload-icon-box">
              <svg width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="#165dff" stroke-width="1.5"><path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>
            </div>
            <div class="upload-text">拖拽文件到此处，或<span class="upload-link">点击选择</span></div>
            <template #tip><div class="upload-tip">支持 DBF / XLSX / XLS / CSV，上传后自动解析入库</div></template>
          </el-upload>
        </el-card>
      </el-col>
      <el-col :xs="24" :lg="14" style="margin-bottom:18px">
        <el-card shadow="never" class="data-card h-full">
          <template #header>
            <div class="card-title-row">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#67c23a" stroke-width="2"><rect x="3" y="3" width="18" height="18" rx="2"/><line x1="3" y1="9" x2="21" y2="9"/><line x1="9" y1="21" x2="9" y2="9"/></svg>
              <span>机场数据概况</span>
            </div>
          </template>
          <el-table :data="airports" stripe size="small" v-if="airports.length" style="width:100%">
            <el-table-column prop="code" label="代码" width="65" />
            <el-table-column prop="name" label="机场" min-width="140" />
            <el-table-column prop="schedule_records" label="运控数据" width="100" align="right">
              <template #default="{row}">{{ (row.schedule_records||0).toLocaleString() }}</template>
            </el-table-column>
            <el-table-column prop="dynamic_records" label="动态数据" width="100" align="right">
              <template #default="{row}">{{ (row.dynamic_records||0).toLocaleString() }}</template>
            </el-table-column>
            <el-table-column label="日期范围" min-width="170">
              <template #default="{row}">
                <span v-if="row.schedule_date_range" class="rng-txt">{{ row.schedule_date_range.start?.slice(0,8) }} ~ {{ row.schedule_date_range.end?.slice(0,8) }}</span>
                <span v-else class="rng-empty">无数据</span>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="80" align="center">
              <template #default="{row}">
                <el-popconfirm title="确定删除全部运控数据？" @confirm="removeAirport(row.code)">
                  <template #reference><el-button size="small" type="danger" link :disabled="!row.schedule_records">删除</el-button></template>
                </el-popconfirm>
              </template>
            </el-table-column>
          </el-table>
          <SkeletonLine v-else :rows="3" />
        </el-card>
      </el-col>
    </el-row>

    <el-card shadow="never" class="data-card">
      <template #header>
        <div class="card-title-row">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="var(--text-tertiary)" stroke-width="2"><path d="M12 20h9"/><path d="M16.5 3.5a2.121 2.121 0 013 3L7 19l-4 1 1-4L16.5 3.5z"/></svg>
          <span>全量数据总览</span>
        </div>
      </template>
      <div class="overview-grid">
        <div v-for="d in overview" :key="d.table" class="ov-item">
          <div class="ov-num">{{ (d.count||0).toLocaleString() }}</div>
          <div class="ov-lbl">{{ d.label }}</div>
        </div>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue"
import { getAirportSummary, getDataOverview, deleteAirportData } from "../api/modules/management.js"
import { rebuildIndex } from "../api/modules/query.js"
import { ElMessage } from "element-plus"
import SkeletonLine from "../components/feedback/SkeletonLine.vue"

const airports = ref([])
const overview = ref([])

async function loadData() {
  try {
    const [a, o] = await Promise.all([getAirportSummary(), getDataOverview()])
    airports.value = a.data
    overview.value = o.data
  } catch (e) {}
}

function onUploadSuccess(r) {
  if (r.success) { ElMessage.success(r.message || "导入成功"); loadData(); rebuildIndex().catch(() => {}) }
}
function onUploadError() { ElMessage.error("上传失败") }

async function removeAirport(c) {
  try { const r = await deleteAirportData(c); ElMessage.success(r.data?.message || "删除成功"); loadData() } catch (e) { ElMessage.error("删除失败") }
}

onMounted(loadData)
</script>

<style scoped>
.data-page { max-width:1400px; }
.page-heading { margin-bottom:20px; }
.page-title { font-size:22px; font-weight:700; color:var(--text-primary); letter-spacing:-.3px; }
.page-desc { font-size:13px; color:var(--text-tertiary); margin-top:2px; }
.h-full { height:100%; }
.card-title-row { display:flex; align-items:center; gap:8px; }

.upload-area { padding:8px 0; }
.upload-area :deep(.el-upload-dragger) {
  background:var(--glass-bg); backdrop-filter:blur(8px);
  border:1px dashed var(--border-color); border-radius:12px; padding:20px; transition:all .25s;
}
.upload-area :deep(.el-upload-dragger:hover) { border-color:#165dff; background:rgba(22,93,255,.04); }
.dark-mode .upload-area :deep(.el-upload-dragger) { background:rgba(255,255,255,.04); }
.upload-area :deep(.el-upload__text) { color:var(--text-secondary); }
.upload-icon-box { width:64px; height:64px; border-radius:16px; margin:0 auto 12px; display:flex; align-items:center; justify-content:center; background:rgba(22,93,255,.06); border:1px dashed rgba(22,93,255,.2); }
.upload-text { font-size:14px; color:var(--text-secondary); }
.upload-link { color:#165dff; font-weight:500; cursor:pointer; }
.upload-tip { font-size:12px; color:var(--text-tertiary); margin-top:6px; }
.rng-txt { font-size:12px; color:var(--text-secondary); }
.rng-empty { font-size:12px; color:var(--text-quaternary); }

.overview-grid { display:grid; grid-template-columns:repeat(auto-fit, minmax(160px, 1fr)); gap:14px; }
.ov-item { text-align:center; padding:22px 12px; border-radius:12px; background:rgba(64,158,255,.04); border:1px solid rgba(64,158,255,.08); transition:all .25s; }
.ov-item:hover { transform:translateY(-2px); box-shadow:0 4px 16px rgba(22,93,255,.1); }
.ov-num { font-size:30px; font-weight:700; color:#165dff; line-height:1.2; }
.dark-mode .ov-num { color:#409eff; }
.ov-lbl { font-size:13px; color:var(--text-tertiary); margin-top:4px; }
</style>
