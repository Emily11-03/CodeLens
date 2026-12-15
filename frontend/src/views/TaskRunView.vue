<template>
  <div>
    <DemoHint text="任务运行页：SSE 实时刷新子任务与工具日志，可取消运行中任务；日志卡右上角显示连接/重连状态。" />
    <HintSpot hint-key="run:sse" text="任务状态来自事件流（SSE）；降级模拟模式下执行很快，你看到的可能是执行快照。" />
    <!-- 初始加载骨架 -->
    <div v-if="!loaded" class="card">
      <SkeletonBlock variant="detail" />
    </div>

    <div v-else>
      <!-- 左右布局：左侧概览 + 右侧日志 -->
      <div class="run-layout">
        <!-- 左侧：任务概览 -->
        <div class="run-left">
          <div class="card">
            <div class="card-title"><span class="title-bar"></span>任务概览</div>
            <div class="task-id-row">
              <span class="text-sub">任务 ID</span>
              <code class="id-code">{{ taskId }}</code>
            </div>
            <div class="status-block">
              <StatusTag
                :status="task?.status || ''"
                :finding-count="task?.findings?.length ?? null"
              />
              <button
                v-if="task"
                class="btn btn-secondary btn-sm"
                style="margin-left:8px"
                :disabled="!canCancel || cancelling"
                :title="canCancel ? '取消该任务' : '仅排队中/运行中任务可取消'"
                @click="onCancel"
              >取消任务</button>
            </div>
            <div v-if="task?.error_message" class="err-box">
              <span class="tag tag-danger">错误</span>
              <div class="text-sub" style="margin-top:6px">{{ task.error_message }}</div>
            </div>
          </div>

          <!-- 两组独立醒目提示卡片，严格区分"未发现问题"与"任务运行失败" -->
          <div v-if="task" class="result-banner" :class="bannerClass">
            <div v-if="bannerIcon" class="rb-icon"><AppIcon :name="bannerIcon" :size="20" /></div>
            <div class="rb-text">{{ bannerText }}</div>
          </div>

          <!-- 材料与统计 -->
          <div class="card" v-if="task">
            <div class="card-title"><span class="title-bar"></span>材料与统计</div>
            <div class="stat-row">
              <span class="text-sub">文件数</span>
              <span class="stat-val">{{ task.summary_stats?.file_count ?? '-' }}</span>
            </div>
            <div class="stat-row">
              <span class="text-sub">子任务</span>
              <span class="stat-val">{{ subtasks.length }} 条</span>
            </div>
            <div class="stat-row">
              <span class="text-sub">正式结论</span>
              <span class="stat-val tag tag-ok">{{ task.summary_stats?.formal ?? 0 }} 条通过核验</span>
            </div>
            <div class="stat-row">
              <span class="text-sub">降级假设</span>
              <span class="stat-val tag tag-warn">{{ task.summary_stats?.assumptions ?? 0 }} 条待确认</span>
            </div>
          </div>

          <!-- V-04：实时结论已并入右侧「工具日志 / 实时结论」Tab，此处不再重复卡片 -->

          <!-- 子任务卡片式布局 -->
          <div class="card">
            <div class="card-title"><span class="title-bar"></span>子任务（主流程）</div>
            <div v-if="subtasks.length === 0" class="text-faint">暂无子任务</div>
            <div class="subtask-grid">
              <div v-for="s in subtasks" :key="s.id" class="subtask-card">
                <div class="st-head">
                  <span class="subtask-order">{{ s.order_index + 1 }}</span>
                  <StatusTag :status="s.status" :show-suffix="false" />
                </div>
                <div class="subtask-title">{{ s.title }}</div>
                <div class="subtask-meta">
                  <span class="text-faint">工具 {{ (s.tool_calls || []).length }} 个</span>
                  <span class="text-faint">耗时 {{ subtaskDuration(s) }}</span>
                </div>
              </div>
            </div>
          </div>

          <!-- succeeded/partial_success 时醒目查看报告按钮 -->
          <div class="card" v-if="task">
            <button
              v-if="canViewReport"
              class="btn btn-primary report-btn"
              @click="$router.push(`/tasks/${taskId}/report`)"
            >
              📄 查看完整报告 →
            </button>
            <button
              v-else
              class="btn btn-secondary"
              @click="$router.push(`/tasks/${taskId}/report`)"
            >
              查看报告 →
            </button>
            <button class="btn btn-secondary" @click="refresh()" style="margin-left:8px">刷新</button>
          </div>
        </div>

        <!-- 右侧：流式日志面板 -->
        <div class="run-right">
          <div class="card log-card">
            <div class="card-title log-title">
              <span class="title-bar"></span>
              <div class="seg miniseg">
                <button class="seg-btn" :class="{ active: rightTab === 'logs' }" @click="rightTab = 'logs'">工具日志</button>
                <button class="seg-btn" :class="{ active: rightTab === 'findings' }" @click="rightTab = 'findings'">实时结论</button>
              </div>
              <span class="tag sse-tag" :class="sseTagClass">{{ sseLabel }}</span>
              <label class="autoscroll" v-show="rightTab === 'logs'">
                <input type="checkbox" v-model="autoScroll" @change="saveAutoScroll" />
                <span>自动滚动到底</span>
              </label>
            </div>
            <!-- 工具日志 Tab -->
            <div v-show="rightTab === 'logs'">
              <div v-if="toolStats.length" class="tool-stats">
                <div v-for="ts in toolStats" :key="ts.name + ts.idx" class="tool-stat-item">
                  <span class="text-sub">{{ ts.name }}</span>
                  <span class="tag" :class="ts.success ? 'tag-ok' : 'tag-danger'">
                    {{ ts.success ? '✓' : '✗' }} {{ ts.duration }}
                  </span>
                </div>
              </div>
              <div v-if="logLines.length === 0" class="text-faint">暂无日志</div>
              <div v-else class="logs-console" ref="logsConsole">
                <div v-for="(ln, i) in logLines" :key="i" class="log-line" :class="`log-${ln.level}`">{{ ln.text }}</div>
              </div>
            </div>
            <!-- 实时结论 Tab -->
            <div v-show="rightTab === 'findings'">
              <EmptyState v-if="!liveFindings.length" icon="🔎" title="尚无实时结论" desc="任务执行过程中，SSE 推送的结论将在此实时显示" />
              <div v-for="f in liveFindings" :key="f.id" class="live-finding">
                <span class="tag" :class="f.is_assumption ? 'tag-warn' : 'tag-ok'">{{ f.is_assumption ? '待确认' : '核验通过' }}</span>
                <span class="tag" :class="`tag-${sevTag(f.severity)}`">{{ f.severity }}</span>
                <span class="live-finding-title">{{ f.title }}</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount, nextTick, watch } from 'vue'
import { useRoute } from 'vue-router'
import api from '../api'
import StatusTag from '../components/StatusTag.vue'
import SkeletonBlock from '../components/SkeletonBlock.vue'
import DemoHint from '../components/DemoHint.vue'
import HintSpot from '../components/HintSpot.vue'
import EmptyState from '../components/EmptyState.vue'
import AppIcon from '../components/AppIcon.vue'
import { useTaskEvents, SSE_STATUS_LABEL } from '../composables/useTaskEvents'
import { usePolling } from '../composables/usePolling'
import { useToast } from '../composables/useToast'
import { confirmDialog } from '../composables/useConfirm'
import { setBreadcrumb } from '../composables/useBreadcrumb'

const route = useRoute()
const toast = useToast()
const taskId = route.params.taskId
const task = ref(null)
const subtasks = ref([])
const loaded = ref(false)
const cancelling = ref(false)
const logsConsole = ref(null)
const AUTO_KEY = 'codelens_log_autoscroll'
const autoScroll = ref(true)
// SSE 实时增量（P1-4）：任务结束前即可看到 finding 卡片与 tool_call 日志
const liveFindings = ref([])
const liveToolLogs = ref([])
const rightTab = ref('logs') // V-04：工具日志 / 实时结论 Tab

function sevTag(s) {
  return { info: 'info', low: 'info', medium: 'warn', high: 'danger', critical: 'danger' }[s] || 'muted'
}

const canViewReport = computed(() =>
  task.value && ['succeeded', 'partial_success'].includes(task.value.status)
)
const canCancel = computed(() =>
  !!task.value && ['queued', 'running'].includes(task.value.status)
)

const bannerClass = computed(() => {
  if (!task.value) return ''
  const s = task.value.status
  if (s === 'failed' || s === 'cancelled') return 'banner-fail'
  if (s === 'succeeded') {
    const n = task.value.findings?.length || 0
    return n === 0 ? 'banner-ok' : 'banner-warn'
  }
  if (s === 'partial_success') return 'banner-warn'
  return ''
})
const bannerIcon = computed(() => {
  if (!task.value) return ''
  const s = task.value.status
  if (s === 'failed') return 'error'
  if (s === 'cancelled') return 'warning'
  if (s === 'succeeded') return (task.value.findings?.length || 0) === 0 ? 'success' : 'warning'
  if (s === 'partial_success') return 'warning'
  return ''
})
const bannerText = computed(() => {
  if (!task.value) return ''
  const s = task.value.status
  if (s === 'failed') return '任务运行失败，请查看工具日志定位问题'
  if (s === 'cancelled') return '任务已取消'
  if (s === 'succeeded') {
    const n = task.value.findings?.length || 0
    return n === 0 ? '分析执行完成，未发现问题' : `分析执行完成，发现 ${n} 项问题`
  }
  if (s === 'partial_success') return '部分成功：存在核验失败项已降级为假设，请查看报告确认'
  if (s === 'running') return '任务运行中…'
  if (s === 'queued') return '任务排队中…'
  return ''
})

const toolStats = computed(() => {
  const stats = []
  let idx = 0
  for (const s of subtasks.value) {
    for (const tc of s.tool_calls || []) {
      let duration = '-'
      if (tc.started_at && tc.finished_at) {
        const ms = new Date(tc.finished_at) - new Date(tc.started_at)
        duration = `${ms}ms`
      }
      stats.push({ name: tc.tool_name, success: tc.success, duration, idx: idx++ })
    }
  }
  return stats
})

function subtaskDuration(s) {
  const calls = s.tool_calls || []
  if (calls.length === 0) return '-'
  let total = 0
  let has = false
  for (const tc of calls) {
    if (tc.started_at && tc.finished_at) {
      total += new Date(tc.finished_at) - new Date(tc.started_at)
      has = true
    }
  }
  return has ? `${total}ms` : '-'
}

const logLines = computed(() => {
  const lines = []
  for (const s of subtasks.value) {
    const stLevel = s.status === 'failed' ? 'error' : (s.status === 'succeeded' ? 'info' : 'warn')
    lines.push({ level: stLevel, text: `[子任务 ${s.order_index + 1}] ${s.title} -> ${s.status}` })
    for (const tc of s.tool_calls || []) {
      const tcLevel = tc.success ? 'info' : 'error'
      lines.push({ level: tcLevel, text: `  [工具] ${tc.tool_name}  success=${tc.success}` })
      if (tc.error_message) lines.push({ level: 'error', text: `  [错误] ${tc.error_message}` })
      if (tc.output_result) {
        const out = tc.output_result
        const isWarn = /warn|警告|deprecat/i.test(out)
        lines.push({ level: isWarn ? 'warn' : 'info', text: `  [输出] ${out}` })
      }
    }
  }
  // P2-3：合并 SSE 实时工具调用（任务结束前即可见，避免只落库后才显示）
  for (const lt of liveToolLogs.value) {
    lines.push({ level: lt.success === false ? 'error' : 'info', text: `[实时工具] ${lt.tool_name}  success=${lt.success}` })
    if (lt.error) lines.push({ level: 'error', text: `  [错误] ${lt.error}` })
  }
  return lines
})

async function refresh() {
  try {
    task.value = await api.getTask(taskId)
    subtasks.value = task.value.subtasks || []
  } catch {
    // 全局拦截器已提示
  } finally {
    loaded.value = true
  }
}

// U-02：消费终态快照，覆盖概览并停掉轮询兜底
function applySnapshot(d) {
  const { type, ...rest } = d
  task.value = { ...(task.value || {}), ...rest }
  subtasks.value = rest.subtasks || subtasks.value
  poll.stop()
}

// F-03 / P1-05：任务终态通知由后端在 finalize_task 落库，前端不再本地写入（单一生产轨）
function onTaskTerminal(status) {
  poll.stop()
  if (status && status !== task.value?.status) refresh()
}

// SSE 事件流（自动重连 + 断线续传 + 终态停轮询）
const { status: sseStatus, connect: connectSSE } = useTaskEvents(taskId, (data) => {
  if (data.type === 'snapshot') {
    // 终态快照（U-02）：用完整详情覆盖并停止轮询兜底
    applySnapshot(data)
    return
  }
  if (data.type === 'task_status' && task.value) {
    task.value.status = data.status
  } else if (data.type === 'subtask') {
    const patch = { id: data.id, title: data.title, status: data.status, order_index: data.orderIndex }
    const idx = subtasks.value.findIndex(s => s.id === data.id)
    if (idx >= 0) subtasks.value[idx] = { ...subtasks.value[idx], ...patch }
    else subtasks.value.push({ ...patch, tool_calls: [] })
  } else if (data.type === 'tool_call') {
    if (!liveToolLogs.value.some(x => x.id === data.id)) {
      liveToolLogs.value.push({
        id: data.id, tool_name: data.tool_name, success: data.success,
        error: data.errorMessage, output: data.output,
      })
    }
  } else if (data.type === 'finding') {
    if (!liveFindings.value.some(x => x.id === data.id)) {
      liveFindings.value.push({ id: data.id, title: data.title, severity: data.severity, is_assumption: data.is_assumption })
    }
  }
}, { onTerminal: onTaskTerminal })
const sseLabel = computed(() => SSE_STATUS_LABEL[sseStatus.value] || sseStatus.value)
const sseTagClass = computed(() => {
  const s = sseStatus.value
  if (s === 'connected' || s === 'done') return 'tag-ok'
  if (s === 'reconnecting' || s === 'connecting') return 'tag-warn'
  if (s === 'failed') return 'tag-danger'
  return 'tag-muted'
})


// N-5 / P1-07：SSE 已连接时挂起兜底轮询；终态由 onTaskTerminal 停止
const poll = usePolling(refresh, 30000, { paused: () => sseStatus.value === 'connected' })

function saveAutoScroll() {
  try {
    localStorage.setItem(AUTO_KEY, autoScroll.value ? '1' : '0')
  } catch {
    /* ignore */
  }
}

async function onCancel() {
  const ok = await confirmDialog({ title: '取消任务', message: '确定取消该任务吗？', confirmText: '取消任务', danger: true })
  if (!ok) return
  cancelling.value = true
  try {
    await api.cancelTask(taskId)
    toast.success('任务已取消')
    // P2-5：取消后用完整详情刷新，避免轻量对象导致统计卡片变 0
    await refresh()
  } catch {
    // 全局拦截器已提示
  } finally {
    cancelling.value = false
  }
}

// 自动滚动到底部
watch(() => logLines.value.length, async () => {
  if (!autoScroll.value) return
  await nextTick()
  if (logsConsole.value) logsConsole.value.scrollTop = logsConsole.value.scrollHeight
})

onMounted(() => {
  try {
    autoScroll.value = localStorage.getItem(AUTO_KEY) !== '0'
  } catch {
    autoScroll.value = true
  }
  setBreadcrumb([
    { label: '首页', to: '/' },
    { label: `任务运行 · ${taskId.slice(0, 8)}` },
  ])
  refresh()
  connectSSE()
  poll.start()
})

onBeforeUnmount(() => {
  poll.stop()
})
</script>

<style scoped>
.run-layout {
  display: grid;
  grid-template-columns: 340px 1fr;
  gap: 16px;
  align-items: start;
}
@media (max-width: 860px) {
  .run-layout { grid-template-columns: 1fr; }
}
.task-id-row { display: flex; align-items: center; gap: 10px; margin-bottom: 12px; }
.id-code {
  font-family: ui-monospace, Consolas, monospace;
  font-size: 11px;
  background: var(--border-soft);
  padding: 3px 8px;
  border-radius: 6px;
  color: var(--text-sub);
  word-break: break-all;
}
.status-block { margin: 8px 0; }
.err-box {
  margin-top: 12px;
  padding: 10px;
  background: var(--danger-bg);
  border-radius: var(--radius-sm);
}
.result-banner {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 14px 16px;
  border-radius: var(--radius);
  margin-bottom: 16px;
  border: 1px solid transparent;
}
.result-banner.banner-ok { background: var(--ok-bg); border-color: var(--ok); color: var(--ok); }
.result-banner.banner-fail { background: var(--danger-bg); border-color: var(--danger-strong); color: var(--danger-strong); }
.result-banner.banner-warn { background: var(--warn-bg); border-color: var(--warn); color: var(--warn); }
.rb-icon { font-size: 22px; }
.rb-text { font-size: 14px; font-weight: 600; }
.stat-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 6px 0;
  border-bottom: 1px solid var(--border-soft);
}
.stat-row:last-child { border-bottom: none; }
.stat-val { font-size: 13px; font-weight: 500; }
.subtask-grid { display: flex; flex-direction: column; gap: 10px; }
.subtask-card {
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 12px;
  background: var(--card);
  transition: box-shadow 0.15s;
}
.subtask-card:hover { box-shadow: var(--shadow); }
.st-head { display: flex; align-items: center; gap: 10px; margin-bottom: 6px; }
.subtask-order {
  width: 22px;
  height: 22px;
  border-radius: 50%;
  background: var(--primary-soft);
  color: var(--primary);
  font-size: 11px;
  font-weight: 600;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.subtask-title { font-size: 13.5px; color: var(--text); font-weight: 500; }
.subtask-meta { display: flex; gap: 12px; margin-top: 6px; }
.report-btn { font-size: 14px; padding: 10px 20px; }
.live-finding {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 0;
  border-bottom: 1px solid var(--border-soft);
  flex-wrap: wrap;
}
.live-finding:last-child { border-bottom: none; }
.live-finding-title { font-size: 13px; color: var(--text); }
.log-card { min-height: 400px; }
.log-title { flex-wrap: wrap; }
.sse-tag { margin-left: 8px; }
.autoscroll {
  margin-left: auto;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: var(--text-secondary);
  font-weight: 400;
  cursor: pointer;
}
.autoscroll input { width: auto; }
.tool-stats { margin-bottom: 14px; }
.tool-stat-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 6px 10px;
  background: var(--border-soft);
  border-radius: 6px;
  margin-bottom: 6px;
}
.logs-console {
  background: var(--console-bg);
  padding: 16px;
  border-radius: var(--radius-sm);
  font-size: 12px;
  line-height: 1.7;
  font-family: ui-monospace, "Cascadia Code", Consolas, monospace;
  max-height: 520px;
  overflow-y: auto;
}
.log-line { white-space: pre-wrap; word-break: break-all; }
.log-info { color: var(--console-info); }
.log-warn { color: var(--console-warn); }
.log-error { color: var(--console-error); }
</style>