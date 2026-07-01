<template>
  <div class="query-page">
    <div class="query-layout">
      <div class="chat-area" ref="chatRef">
        <!-- 欢迎 -->
        <div v-if="messages.length === 0" class="welcome-area">
          <div class="welcome-icon-box">
            <div class="welcome-glow"></div>
            <svg width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
              <path d="M21 15a2 2 0 01-2 2H7l-4 4V5a2 2 0 012-2h14a2 2 0 012 2z"/>
              <line x1="12" y1="8" x2="12" y2="14"/><line x1="9" y1="11" x2="15" y2="11"/>
            </svg>
          </div>
          <h2 class="welcome-title">智能问数</h2>
          <p class="welcome-sub">输入自然语言查询航班运营数据，AI 自动分析并生成图表</p>
          <div class="example-grid">
            <div v-for="ex in examples" :key="ex" class="example-item" @click="ask(ex)">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
              <span>{{ ex }}</span>
            </div>
          </div>
        </div>

        <!-- 消息列表 -->
        <div v-for="(msg, i) in messages" :key="i" :class="['msg-row', msg.role]">
          <div class="msg-avatar">
            <svg v-if="msg.role === 'user'" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M20 21v-2a4 4 0 00-4-4H8a4 4 0 00-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>
            <svg v-else width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="2" y="2" width="20" height="8" rx="2" ry="2"/><rect x="2" y="14" width="20" height="8" rx="2" ry="2"/><path d="M6 6h.01M6 18h.01"/></svg>
          </div>
          <div class="msg-body">
            <div class="msg-name">{{ msg.role === 'user' ? '我' : 'AI 助手' }}</div>
            <div class="msg-bubble" :class="msg.role">
              <div class="msg-text" v-html="renderText(msg.content)"></div>

              <div v-if="msg.data && msg.data.length > 0 && msg.data.length <= 100" class="msg-table">
                <el-table :data="msg.data" size="small" border stripe max-height="280" style="width:100%">
                  <el-table-column v-for="col in Object.keys(msg.data[0])" :key="col" :prop="col" :label="col" min-width="90" show-overflow-tooltip />
                </el-table>
              </div>

              <div v-if="msg.chart_data && msg.chart_data.values && msg.chart_data.values.length" class="msg-chart">
                <AutoChart
                  :type="msg.chart_type || 'bar'"
                  :labels="msg.chart_data.labels || []"
                  :values="msg.chart_data.values || []"
                  height="240px"
                />
              </div>
            </div>

            <div class="msg-actions">
              <button class="act-btn" :class="{ active: msg.ttsPlaying }" @click="toggleTTS(msg, i)" title="朗读">
                <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M11 5L6 9H2v6h4l5 4V5z"/><path d="M19.07 4.93a10 10 0 010 14.14M15.54 8.46a5 5 0 010 7.07"/></svg>
              </button>
              <button class="act-btn" @click="copyText(msg.content)" title="复制">
                <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="9" y="9" width="13" height="13" rx="2" ry="2"/><path d="M5 15H4a2 2 0 01-2-2V4a2 2 0 012-2h9a2 2 0 012 2v1"/></svg>
              </button>
            </div>
          </div>
        </div>

        <!-- Loading / Error -->
        <QueryLoading v-if="loading" />
        <QueryError v-if="error" :message="error" :retryable="true" @retry="retryLast" />
      </div>

      <!-- 输入区 -->
      <div class="input-area">
        <div class="input-row">
          <button class="inp-btn" :class="{ listening }" @click="toggleVoice" :title="listening ? '停止' : '语音'">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 1a3 3 0 00-3 3v8a3 3 0 006 0V4a3 3 0 00-3-3z"/><path d="M19 10v2a7 7 0 01-14 0v-2"/><line x1="12" y1="19" x2="12" y2="23"/><line x1="8" y1="23" x2="16" y2="23"/></svg>
          </button>
          <div class="input-box">
            <input v-model="question" :disabled="loading || listening" :placeholder="listening ? '聆听中...' : '输入航班查询问题...'" @keyup.enter="ask(question)" class="chat-input" />
          </div>
          <button class="send-btn" :disabled="!question.trim() || loading" @click="ask(question)">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="22" y1="2" x2="11" y2="13"/><path d="M22 2l-7 20-4-9-9-4 20-7z"/></svg>
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, nextTick, onUnmounted } from "vue"
import { ElMessage } from "element-plus"
import AutoChart from "../components/charts/AutoChart.vue"
import QueryLoading from "../components/feedback/QueryLoading.vue"
import QueryError from "../components/feedback/QueryError.vue"
import { useQuery } from "../composables/useQuery.js"
import { renderMarkdown } from "../utils/format.js"

const question = ref("")
const { loading, error, result, messages, ask: doAsk } = useQuery()
const chatRef = ref(null)
const listening = ref(false)
let recognition = null
const synth = window.speechSynthesis

const examples = [
  "张家界有多少出港航班？",
  "衡阳机场平均客座率是多少？",
  "哪个航空公司旅客量最多？",
  "航班延误率是多少？",
  "张家界有哪些热门航线？",
  "各机型平均客座率排名",
]

function renderText(t) { return renderMarkdown(t) }

async function ask(q) {
  const query = typeof q === "string" ? q.trim() : question.value.trim()
  if (!query || loading.value) return
  question.value = ""
  await doAsk(query)
  await scrollBottom()
}

async function retryLast() {
  const lastUser = [...messages.value].reverse().find(m => m.role === "user")
  if (lastUser) {
    messages.value = messages.value.slice(0, -2)
    await doAsk(lastUser.content)
    await scrollBottom()
  }
}

async function scrollBottom() {
  await nextTick()
  if (chatRef.value) chatRef.value.scrollTop = chatRef.value.scrollHeight
}

function copyText(t) {
  navigator.clipboard.writeText(t).then(() => ElMessage.success("已复制")).catch(() => ElMessage.warning("复制失败"))
}

function initSR() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition
  if (!SR) return null
  const r = new SR(); r.lang = "zh-CN"; r.continuous = false; r.interimResults = false
  r.onresult = (e) => { question.value = e.results[0][0].transcript; listening.value = false; nextTick(() => ask(question.value)) }
  r.onerror = () => { listening.value = false }; r.onend = () => { listening.value = false }
  return r
}

function toggleVoice() {
  if (listening.value) { recognition?.stop(); listening.value = false; return }
  if (!recognition) { recognition = initSR(); if (!recognition) { ElMessage.warning("语音识别需要 Chrome 或 Edge"); return } }
  listening.value = true
  try { recognition.start() } catch (e) { listening.value = false }
}

function toggleTTS(msg, i) {
  if (msg.ttsPlaying) { synth.cancel(); messages.value[i].ttsPlaying = false; return }
  messages.value[i].ttsPlaying = true
  const u = new SpeechSynthesisUtterance(msg.content)
  u.lang = "zh-CN"; u.rate = 1.1
  u.onend = () => { messages.value[i].ttsPlaying = false }
  u.onerror = () => { messages.value[i].ttsPlaying = false }
  synth.speak(u)
}

onUnmounted(() => { synth?.cancel(); recognition?.abort() })
</script>

<style scoped>
.query-page { display:flex; flex-direction:column; height:calc(100vh - 56px); }
.query-layout { flex:1; display:flex; flex-direction:column; max-width:960px; margin:0 auto; width:100%; }
.chat-area { flex:1; overflow-y:auto; padding:24px 4px 16px; margin-bottom:14px; scroll-behavior:smooth; }

.welcome-area { text-align:center; padding:50px 20px 30px; }
.welcome-icon-box { width:72px; height:72px; border-radius:20px; margin:0 auto 20px; position:relative; display:flex; align-items:center; justify-content:center; background:linear-gradient(135deg,#165dff,#722ed1); box-shadow:0 8px 32px rgba(22,93,255,.3); }
.welcome-glow { position:absolute; inset:-4px; border-radius:24px; background:linear-gradient(135deg,#165dff,transparent 60%); opacity:.15; animation:wGlow 2s ease-in-out infinite; }
@keyframes wGlow { 0%,100%{opacity:.1;transform:scale(1)} 50%{opacity:.2;transform:scale(1.06)} }
.welcome-title { font-size:26px; font-weight:700; color:var(--text-primary); letter-spacing:-.3px; margin-bottom:6px; }
.welcome-sub { font-size:14px; color:var(--text-tertiary); margin-bottom:28px; }
.example-grid { display:flex; flex-wrap:wrap; gap:8px; justify-content:center; max-width:620px; margin:0 auto; }
.example-item { display:flex; align-items:center; gap:6px; padding:7px 16px; border-radius:10px; cursor:pointer; font-size:13px; color:var(--text-secondary); background:var(--glass-bg); backdrop-filter:blur(8px); border:1px solid var(--border-color); transition:all .25s; }
.example-item:hover { background:linear-gradient(135deg,rgba(22,93,255,.1),rgba(114,46,209,.06)); border-color:rgba(22,93,255,.2); transform:translateY(-2px); box-shadow:0 6px 16px rgba(22,93,255,.1); }
.example-item svg { color:#165dff; flex-shrink:0; }

.msg-row { display:flex; gap:12px; margin-bottom:22px; animation:fM .35s ease; }
.msg-row.user { flex-direction:row-reverse; }
@keyframes fM { from{opacity:0;transform:translateY(10px)} to{opacity:1;transform:translateY(0)} }
.msg-avatar { width:34px; height:34px; border-radius:50%; flex-shrink:0; display:flex; align-items:center; justify-content:center; }
.msg-row.assistant .msg-avatar { background:linear-gradient(135deg,#165dff,#722ed1); color:#fff; box-shadow:0 4px 12px rgba(22,93,255,.25); }
.msg-row.user .msg-avatar { background:var(--border-color); color:var(--text-tertiary); }
.msg-body { max-width:78%; min-width:0; }
.msg-row.user .msg-body { display:flex; flex-direction:column; align-items:flex-end; }
.msg-name { font-size:11px; color:var(--text-tertiary); margin-bottom:4px; padding:0 4px; }
.msg-bubble { padding:12px 16px; border-radius:14px; font-size:14px; line-height:1.7; word-break:break-word; position:relative; transition:all .2s; }
.msg-bubble.assistant { background:var(--glass-bg); backdrop-filter:blur(12px); border:1px solid var(--border-color); color:var(--text-primary); border-top-left-radius:4px; box-shadow:0 2px 8px rgba(0,0,0,.04); }
.msg-bubble.user { background:linear-gradient(135deg,#165dff,#4080ff); color:#fff; border-top-right-radius:4px; box-shadow:0 4px 16px rgba(22,93,255,.2); }
.msg-text :deep(strong) { font-weight:600; }
.msg-table { margin-top:10px; max-width:100%; overflow-x:auto; }
.msg-chart { margin-top:10px; padding:6px; background:rgba(0,0,0,.02); border-radius:10px; }
.dark-mode .msg-chart { background:rgba(255,255,255,.02); }
.msg-actions { display:flex; gap:2px; margin-top:4px; padding:0 4px; }
.msg-row.user .msg-actions { justify-content:flex-end; }
.act-btn { width:28px; height:28px; border-radius:8px; border:none; background:transparent; color:var(--text-quaternary); cursor:pointer; display:flex; align-items:center; justify-content:center; transition:all .15s; }
.act-btn:hover { background:var(--border-color); color:var(--text-secondary); }
.act-btn.active { color:#165dff; }

.input-area { background:var(--glass-bg); backdrop-filter:blur(16px); border-radius:16px; padding:10px 14px; margin-bottom:8px; border:1px solid var(--border-color); box-shadow:0 4px 20px rgba(0,0,0,.04); }
.input-row { display:flex; gap:10px; align-items:center; }
.inp-btn { width:40px; height:40px; border-radius:12px; border:1px solid var(--border-color); background:transparent; color:var(--text-tertiary); cursor:pointer; flex-shrink:0; display:flex; align-items:center; justify-content:center; transition:all .2s; }
.inp-btn:hover { border-color:#165dff; color:#165dff; background:rgba(22,93,255,.06); }
.inp-btn.listening { border-color:#f56c6c; color:#f56c6c; background:rgba(245,108,108,.08); animation:mp 1s ease-in-out infinite; }
@keyframes mp { 0%,100%{box-shadow:0 0 0 0 rgba(245,108,108,.2)} 50%{box-shadow:0 0 0 8px rgba(245,108,108,0)} }
.input-box { flex:1; }
.chat-input { width:100%; height:40px; border:none; outline:none; font-size:14px; color:var(--text-primary); background:transparent; font-family:inherit; }
.chat-input::placeholder { color:var(--text-quaternary); }
.send-btn { width:40px; height:40px; border-radius:12px; border:none; background:linear-gradient(135deg,#165dff,#722ed1); color:#fff; cursor:pointer; flex-shrink:0; display:flex; align-items:center; justify-content:center; transition:all .25s; box-shadow:0 4px 14px rgba(22,93,255,.25); }
.send-btn:hover:not(:disabled) { transform:translateY(-2px); box-shadow:0 6px 20px rgba(22,93,255,.35); }
.send-btn:disabled { background:var(--border-color); color:var(--text-quaternary); cursor:not-allowed; box-shadow:none; }
</style>
