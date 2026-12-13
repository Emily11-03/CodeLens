// 统一轮询调度（N-5 / P2）
// - 页面隐藏（document.hidden）时自动跳过本轮请求，切回前台后按原间隔继续；
// - 支持 paused 判定：SSE 活跃或任务已终态时挂起兜底轮询，避免与主通道重复刷新；
// - 组件卸载自动清理，页面只需 start()，不再各自散落 setInterval。
import { onBeforeUnmount } from 'vue'

export function usePolling(task, interval, options = {}) {
  const { paused } = options
  let timer = null

  function tick() {
    if (typeof document !== 'undefined' && document.hidden) return
    if (typeof paused === 'function' && paused()) return
    task()
  }

  function start() {
    stop()
    timer = setInterval(tick, interval)
  }

  function stop() {
    if (timer) {
      clearInterval(timer)
      timer = null
    }
  }

  onBeforeUnmount(stop)
  return { start, stop }
}