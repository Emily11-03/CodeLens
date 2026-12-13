// 全局二次确认弹窗（Promise 化）
// 用法：const ok = await confirmDialog({ title:'删除文档', message:'不可恢复', danger:true })
import { reactive } from 'vue'

let resolver = null

export const confirmState = reactive({
  visible: false,
  title: '请确认',
  message: '',
  confirmText: '确定',
  cancelText: '取消',
  danger: false,
})

export function confirmDialog(opts = {}) {
  return new Promise((resolve) => {
    confirmState.title = opts.title || '请确认'
    confirmState.message = opts.message || ''
    confirmState.confirmText = opts.confirmText || '确定'
    confirmState.cancelText = opts.cancelText || '取消'
    confirmState.danger = !!opts.danger
    resolver = resolve
    confirmState.visible = true
  })
}

export function resolveConfirm(val) {
  if (resolver) resolver(val)
  resolver = null
  confirmState.visible = false
}