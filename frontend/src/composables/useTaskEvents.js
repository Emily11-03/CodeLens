// SSE 任务事件流封装：自动重连 + 断线续传 + 终态回调
// 后端 /tasks/{id}/events 为事件流水增量流（终态推送 snapshot + done 后结束）。
// - 收到 done 主动关闭，不触发重连；
// - 异常断开按指数退避重连（最多 5 次），并携带 ?after=<lastSeq> 续传，避免重复事件（P1-01）；
// - 终态（task_status 终态 / snapshot / done）通过 onTerminal 通知页面停止兜底轮询（P1-07）。
import { ref, onBeforeUnmount } from 'vue'

const MAX_RETRY = 5
const TERMINAL_STATUS = ['succeeded', 'partial_success', 'failed', 'cancelled']

// 事件字段归一化层（P1-4）：兼容后端 order/error/output 与前端 order_index/error_message/output_result 两种命名
function normalizeEvent(e) {
  return {
    ...e,
    orderIndex: e.order_index !== undefined ? e.order_index : (e.order !== undefined ? e.order : 0),
    errorMessage: e.error_message !== undefined ? e.error_message : (e.error || ''),
    output: e.output_result !== undefined ? e.output_result : (e.output || ''),
  }
}

export const SSE_STATUS_LABEL = {
  idle: '未连接',
  connecting: '连接中…',
  connected: '已连接',
  reconnecting: '重连中…',
  done: '已完成',
  failed: '连接失败 · 使用低频兜底刷新',
}

export function useTaskEvents(taskId, onMessage, options = {}) {
  const onTerminal = typeof options.onTerminal === 'function' ? options.onTerminal : null
  const status = ref('idle')
  let es = null
  let retry = 0
  let finished = false
  let timer = null
  let lastSeq = 0
  let terminalNotified = false

  function cleanupSocket() {
    if (timer) { clearTimeout(timer); timer = null }
    if (es) { try { es.close() } catch { /* ignore */ } es = null }
  }

  // 仅在任务真正进入终态时通知页面停止兜底轮询；
  // 超时 snapshot / 未终态事件不触发（T3-1：超时快照不得让页面永久停止）。
  function notifyTerminal(payload) {
    if (terminalNotified || !onTerminal) return
    const st = payload && payload.status ? payload.status : ''
    if (TERMINAL_STATUS.includes(st)) {
      terminalNotified = true
      onTerminal(st)
    }
  }

  function scheduleRetry() {
    if (finished) return
    if (retry >= MAX_RETRY) { status.value = 'failed'; return }
    retry += 1
    status.value = 'reconnecting'
    timer = setTimeout(connect, 800 * retry)
  }

  function connect() {
    cleanupSocket()
    if (finished) return
    status.value = retry === 0 ? 'connecting' : 'reconnecting'
    // P1-01：手动重连无法自定义 Last-Event-ID 请求头，改用 after 查询参数续传
    const suffix = lastSeq > 0 ? `?after=${lastSeq}` : ''
    try {
      es = new EventSource(`/api/tasks/${taskId}/events${suffix}`)
    } catch {
      scheduleRetry()
      return
    }
    es.onopen = () => { status.value = 'connected'; retry = 0 }
    es.onmessage = (ev) => {
      let raw
      try { raw = JSON.parse(ev.data) } catch { return }
      if (raw.type === 'done') {
        const st = raw.status || ''
        if (TERMINAL_STATUS.includes(st)) {
          finished = true
          status.value = 'done'
          cleanupSocket()
          if (!terminalNotified && onTerminal) {
            terminalNotified = true
            onTerminal(st)
          }
        } else {
          // done 但任务未终态：不永久停止，续传重连兜底直到终态（T3-1）
          status.value = 'reconnecting'
          try { es.close() } catch { /* ignore */ }
          es = null
          scheduleRetry()
        }
        return
      }
      if (typeof raw.seq === 'number' && raw.seq > lastSeq) lastSeq = raw.seq
      const data = normalizeEvent(raw)
      if (typeof onMessage === 'function') onMessage(data)
      notifyTerminal(data)
    }
    es.onerror = () => {
      if (finished) return
      try { es.close() } catch { /* ignore */ }
      es = null
      scheduleRetry()
    }
  }

  function close() {
    finished = true
    cleanupSocket()
  }

  onBeforeUnmount(close)

  return { status, connect, close }
}