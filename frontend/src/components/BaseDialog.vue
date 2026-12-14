<!-- 可访问对话框基础组件（v3.0 A-06）
  - role="dialog" + aria-modal；Esc 关闭；遮罩点击关闭（可配置）；Tab 焦点陷阱；关闭后焦点还原。
  - 用法：<BaseDialog :visible="x" title="标题" @close="x=false"><内容/></BaseDialog>
-->
<template>
  <Teleport to="body">
    <transition name="dialog-fade">
      <div v-if="visible" class="bd-mask" @click.self="onMask">
        <div
          ref="box"
          class="bd-box"
          role="dialog"
          aria-modal="true"
          :aria-label="ariaLabel || title || '对话框'"
          tabindex="-1"
        >
          <div v-if="title || $slots.header" class="bd-head">
            <slot name="header"><h3 class="bd-title">{{ title }}</h3></slot>
            <button class="bd-close" aria-label="关闭对话框" @click="close">×</button>
          </div>
          <div class="bd-body"><slot /></div>
          <div v-if="$slots.footer" class="bd-foot"><slot name="footer" /></div>
        </div>
      </div>
    </transition>
  </Teleport>
</template>

<script setup>
import { ref, watch, nextTick } from 'vue'

const props = defineProps({
  visible: { type: Boolean, default: false },
  title: { type: String, default: '' },
  ariaLabel: { type: String, default: '' },
  closeOnMask: { type: Boolean, default: true },
})
const emit = defineEmits(['close'])

const box = ref(null)
let lastActive = null

function close() { emit('close') }
function onMask() { if (props.closeOnMask) close() }

function focusables() {
  if (!box.value) return []
  return Array.from(
    box.value.querySelectorAll('button,[href],input,select,textarea,[tabindex]:not([tabindex="-1"])')
  ).filter((el) => !el.disabled && el.offsetParent !== null)
}

function onKeydown(e) {
  if (e.key === 'Escape') { e.stopPropagation(); close(); return }
  if (e.key !== 'Tab') return
  const list = focusables()
  if (!list.length) return
  const first = list[0]
  const last = list[list.length - 1]
  if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus() }
  else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus() }
}

watch(() => props.visible, async (v) => {
  if (v) {
    lastActive = document.activeElement
    await nextTick()
    const list = focusables()
    ;(list[0] || box.value)?.focus?.()
    window.addEventListener('keydown', onKeydown, true)
  } else {
    window.removeEventListener('keydown', onKeydown, true)
    if (lastActive && typeof lastActive.focus === 'function') lastActive.focus()
  }
})
</script>

<style scoped>
.bd-mask {
  position: fixed; inset: 0; z-index: 3000;
  background: var(--mask-bg);
  display: flex; align-items: center; justify-content: center;
  padding: 20px;
}
.bd-box {
  background: var(--card-bg);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-overlay);
  width: 640px; max-width: 94vw; max-height: 88vh;
  overflow-y: auto; padding: 24px;
  outline: none;
}
.bd-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 12px; }
.bd-title { font-size: var(--fs-title); font-weight: 600; color: var(--text-primary); }
.bd-close {
  background: none; border: none; font-size: 22px; line-height: 1;
  color: var(--text-secondary); cursor: pointer; padding: 2px 6px; border-radius: 6px;
}
.bd-close:hover { background: var(--border-soft); color: var(--text-primary); }
.bd-body { margin-top: 12px; }
.bd-foot { margin-top: 20px; display: flex; justify-content: flex-end; gap: 10px; }
.dialog-fade-enter-active, .dialog-fade-leave-active { transition: opacity var(--dur-2) var(--ease); }
.dialog-fade-enter-from, .dialog-fade-leave-to { opacity: 0; }
</style>