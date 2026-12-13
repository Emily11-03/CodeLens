// 演示模式（答辩加分项）：开启后在指定页面显示轻量讲解气泡
// 持久化于 localStorage["codelens_demo_mode"]
import { ref } from 'vue'

const KEY = 'codelens_demo_mode'

function read() {
  try {
    return localStorage.getItem(KEY) === '1'
  } catch {
    return false
  }
}

export const demoMode = ref(read())

export function setDemoMode(v) {
  demoMode.value = !!v
  try {
    localStorage.setItem(KEY, v ? '1' : '0')
  } catch {
    /* ignore */
  }
}

export function useDemoMode() {
  return { demoMode, setDemoMode }
}