// 上下文功能提示（v3.0 4.3-2）
// 按页面与 localStorage 键控制一次性行内提示；支持「重置全部提示」。
import { reactive } from 'vue'

const PREFIX = 'codelens:hint:'
const dismissed = reactive({})

function load(key) {
  try {
    dismissed[key] = localStorage.getItem(PREFIX + key) === '1'
  } catch {
    dismissed[key] = false
  }
  return dismissed[key]
}

export function useHints() {
  return {
    // 是否已关闭该提示（首次访问读 localStorage）
    isDismissed(key) {
      return key in dismissed ? dismissed[key] : load(key)
    },
    // 关闭某条提示并持久化
    dismiss(key) {
      try { localStorage.setItem(PREFIX + key, '1') } catch { /* ignore */ }
      dismissed[key] = true
    },
    // 重置全部提示（设置页「重置提示」）
    resetAll() {
      try {
        Object.keys(localStorage)
          .filter((k) => k.startsWith(PREFIX))
          .forEach((k) => localStorage.removeItem(k))
      } catch { /* ignore */ }
      Object.keys(dismissed).forEach((k) => { dismissed[k] = false })
    },
  }
}