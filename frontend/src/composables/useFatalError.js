// 全局致命错误状态：用于区分「渲染错误」与「普通异常」（P0-2）。
// 渲染阶段的错误会导致页面残缺，仅弹 Toast 无法弥补，应展示明确的错误页并提供重载入口。
import { ref } from 'vue'

export const fatalError = ref('')

export function setFatalError(msg) {
  fatalError.value = msg || '页面渲染发生严重错误'
}

export function clearFatalError() {
  fatalError.value = ''
}