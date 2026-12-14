<!-- 公共任务监控组件（P1 五页复用）
  - 复用 Task/Subtask/SSE 流水线：轮询 getTask + SSE 事件流（自动重连 + 状态提示）
  - 展示任务状态标签、子任务卡片、深色三色控制台日志（可自动滚动）
  - 任务到达终态时 emit('done', status)
-->
<template>
  <div class="task-monitor">
    <div class="tm-head">
      <StatusTag :status="task?.status || ''" />
      <span class="text-faint">任务 {{ (taskId || '').slice(0, 8) }}</span>
      <span class="tag sse-tag" :class="sseTagClass">{{ sseLabel }}</span>
    </div>

    <div class="tm-subtasks" v-if="subtasks.length">
      <div v-for="s in subtasks" :key="s.id" class="tm-sub">
        <span class="tm-order">{{ s.order_index + 1 }}</span>
        <StatusTag :status="s.status" :show-suffix="false" />
        <span class="tm-sub-title">{{ s.title }}</span>
        <span class="text-faint tm-dur">{{ subtaskDuration(s) }}</span>
      </div>
    </div>

    <div class="logs-console" ref="logsConsole">
      <div v-if="logLines.length === 0" class="log-line log-info">等待执行日志…</div>
      <div v-for="(ln, i) in logLines" :key="i" class="log-line" :class="`log-${ln.level}`">{{ ln.text }}</div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, nextTick, watch } from 'vue'
import api from '../api'
import StatusTag from './StatusTag.vue'
import { useTaskEvents, SSE_STATUS_LABEL } from '../composables/useTaskEvents'
import { usePolling } from '../composables/usePolling'

const props = defineProps({ taskId: { type: String, default: '' } })
const emit = defineEmits(['done'])

const task = ref(null)
const subtasks = ref([])
const doneFired = ref(false)
const logsConsole = ref(null)
const AUTO_KEY = 'codelens_log_autoscroll'
const autoScroll = ref(true)

const TERMINAL = ['succeeded', 'partial_success', 'failed', 'cancelled']

function subtaskDuration(s) {
  const calls = s.tool_calls || []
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
      lines.push({ level: tc.success ? 'info' : 'error', text: `  [工具] ${tc.tool_name}  success=${tc.success}` })
      if (tc.error_message) lines.push({ level: 'error', text: `  [错误] ${tc.error_message}` })
      if (tc.output_result) {
        const isWarn = /warn|警告|deprecat/i.test(tc.output_result)
        lines.push({ level: isWarn ? 'warn' : 'info', text: `  [输出] ${tc.output_result}` })
      }
    }
  }
  return lines
})

async function refresh() {
  try {
    task.value = await api.getTask(props.taskId)
    subtasks.value = task.value.subtasks || []
    if (TERMINAL.includes(task.value.status) && !doneFired.value) {
      doneFired.value = true
      emit('done', task.value.status)
    }
  } catch {
    // 全局拦截器已提示
  }
}

// SSE（自动重连 + 状态提示）；收到任意事件即刷新快照
const { status: sseStatus, connect: connectSSE } = useTaskEvents(props.taskId, () => refresh())
const sseLabel = computed(() => SSE_STATUS_LABEL[sseStatus.value] || sseStatus.value)
const sseTagClass = computed(() => {
  const s = sseStatus.value
  if (s === 'connected' || s === 'done') return 'tag-ok'
  if (s === 'reconnecting' || s === 'connecting') return 'tag-warn'
  if (s === 'failed') return 'tag-danger'
  return 'tag-muted'
})

// N-5：SSE 已连接或任务已终态时挂起兜底轮询；页面隐藏时 usePolling 自动跳过
const poll = usePolling(refresh, 3000, {
  paused: () => sseStatus.value === 'connected' || doneFired.value,
})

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
  refresh()
  connectSSE()
  poll.start()
})
</script>

<style scoped>
.task-monitor { display: flex; flex-direction: column; gap: 12px; }
.tm-head { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.sse-tag { margin-left: auto; }
.tm-subtasks { display: flex; flex-direction: column; gap: 8px; }
.tm-sub {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  background: var(--card-bg);
}
.tm-order {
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
.tm-sub-title { font-size: 13px; color: var(--text-primary); flex: 1; }
.tm-dur { flex-shrink: 0; }
.logs-console {
  background: var(--console-bg);
  padding: 14px;
  border-radius: var(--radius-sm);
  font-size: 12px;
  line-height: 1.7;
  font-family: ui-monospace, "Cascadia Code", Consolas, monospace;
  max-height: 320px;
  overflow-y: auto;
}
.log-line { white-space: pre-wrap; word-break: break-all; }
.log-info { color: var(--console-info); }
.log-warn { color: var(--console-warn); }
.log-error { color: var(--console-error); }
</style>