// 全局 Toast 提示（成功 / 警告 / 错误 / 信息 四种）
// 用法：const toast = useToast(); toast.success('已复制')
import { reactive } from 'vue'

let seq = 0
export const toasts = reactive([])

export function removeToast(id) {
  const i = toasts.findIndex(t => t.id === id)
  if (i >= 0) toasts.splice(i, 1)
}

export function pushToast(type, message, duration = 3000) {
  if (!message) return -1
  const id = ++seq
  toasts.push({ id, type, message })
  if (duration > 0) setTimeout(() => removeToast(id), duration)
  return id
}

export function useToast() {
  return {
    toasts,
    remove: removeToast,
    // 错误停留更久，便于阅读；警告次之；全部支持手动关闭（ToastHost 的 × 按钮）
    success: (m, d) => pushToast('success', m, d ?? 3000),
    info: (m, d) => pushToast('info', m, d ?? 3500),
    warning: (m, d) => pushToast('warning', m, d ?? 4500),
    error: (m, d) => pushToast('error', m, d ?? 6000),
  }
}