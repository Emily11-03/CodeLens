// v-tooltip 指令：统一悬浮提示，气泡最大宽度受控，避免超长溢出
// 用法：<span v-tooltip="fullText">截断文本</span>
let tipEl = null

function ensureEl() {
  if (!tipEl) {
    tipEl = document.createElement('div')
    tipEl.className = 'global-tooltip'
    tipEl.style.display = 'none'
    document.body.appendChild(tipEl)
  }
  return tipEl
}

function show(text, target) {
  if (!text) return
  const el = ensureEl()
  el.textContent = text
  el.style.display = 'block'
  const r = target.getBoundingClientRect()
  el.style.left = '0px'
  el.style.top = '0px'
  const tw = el.offsetWidth
  const th = el.offsetHeight
  let left = r.left
  const maxLeft = window.innerWidth - tw - 8
  if (left > maxLeft) left = Math.max(8, maxLeft)
  let top = r.bottom + 8
  if (top + th > window.innerHeight - 8) top = Math.max(8, r.top - th - 8)
  el.style.left = left + 'px'
  el.style.top = top + 'px'
}

function hide() {
  if (tipEl) tipEl.style.display = 'none'
}

export default {
  mounted(el, binding) {
    el.__tip = binding.value
    el.__tipEnter = () => show(el.__tip, el)
    el.__tipLeave = hide
    el.addEventListener('mouseenter', el.__tipEnter)
    el.addEventListener('mouseleave', el.__tipLeave)
  },
  updated(el, binding) {
    el.__tip = binding.value
  },
  unmounted(el) {
    el.removeEventListener('mouseenter', el.__tipEnter)
    el.removeEventListener('mouseleave', el.__tipLeave)
  },
}