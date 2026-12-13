// 统一复制文本工具（优先 Clipboard API，回退 execCommand）
export async function copyText(text) {
  const value = String(text == null ? '' : text)
  try {
    if (navigator.clipboard && window.isSecureContext !== false) {
      await navigator.clipboard.writeText(value)
      return true
    }
  } catch {
    /* 回退 */
  }
  try {
    const ta = document.createElement('textarea')
    ta.value = value
    ta.style.position = 'fixed'
    ta.style.opacity = '0'
    document.body.appendChild(ta)
    ta.select()
    const ok = document.execCommand('copy')
    ta.remove()
    return ok
  } catch {
    return false
  }
}