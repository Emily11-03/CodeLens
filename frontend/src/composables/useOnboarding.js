// 新手引导状态机（v3.0 F-01）
// 状态：idle → active → done | skipped；完成/跳过后写入 localStorage，不再自动弹出。
import { ref } from 'vue'

const KEY = 'codelens:onboarding:v1'

// 全局响应式状态，供 OnboardingTour / App / 设置页共享
export const onboardingState = ref('idle') // idle | active | done | skipped

export function hasCompletedOnboarding() {
  try {
    const v = localStorage.getItem(KEY)
    return v === 'done' || v === 'skipped'
  } catch {
    return true // 无法访问存储时视为已完成，避免反复打扰
  }
}

export function startOnboarding() {
  onboardingState.value = 'active'
}

export function finishOnboarding(result = 'done') {
  onboardingState.value = result
  try { localStorage.setItem(KEY, result) } catch { /* ignore */ }
}

// 设置页「重播引导」：清除记录并进入 active
export function resetOnboarding() {
  try { localStorage.removeItem(KEY) } catch { /* ignore */ }
  onboardingState.value = 'active'
}