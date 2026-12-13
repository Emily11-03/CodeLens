// 全局快捷键（v3.0 4.3-3）：? 或 Ctrl+/ 打开帮助中心。
// 输入框/可编辑区域聚焦时不拦截，避免干扰正常输入；Esc 关闭浮层由各浮层组件自行处理。
import { onMounted, onBeforeUnmount } from 'vue'
import { useRouter } from 'vue-router'

export function useKeyboardShortcuts() {
  const router = useRouter()

  function handler(e) {
    const el = e.target
    const tag = (el?.tagName || '').toLowerCase()
    const typing = tag === 'input' || tag === 'textarea' || el?.isContentEditable
    if (typing) return

    // ? （Shift+/）或 Ctrl+/ → 帮助中心
    if (e.key === '?' || (e.ctrlKey && e.key === '/')) {
      e.preventDefault()
      if (router.currentRoute.value.path !== '/help') router.push('/help')
    }
  }

  onMounted(() => window.addEventListener('keydown', handler))
  onBeforeUnmount(() => window.removeEventListener('keydown', handler))
}