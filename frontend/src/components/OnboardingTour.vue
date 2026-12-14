<!-- 新手引导（v3.0 F-01 / 4.3-1）
  - 4 步分步引导；全屏遮罩 + 居中说明卡；支持 上一步/下一步/跳过/完成；Esc 关闭。
  - 触发由 App 依据 useOnboarding 状态控制（首次自动、设置页可重播）。
-->
<template>
  <Teleport to="body">
    <div v-if="active" class="tour-root" role="dialog" aria-modal="true" aria-label="新手引导">
      <div class="tour-mask" @click="skip"></div>
      <div class="tour-card" ref="card" tabindex="-1">
        <div class="tour-step">步骤 {{ index + 1 }} / {{ steps.length }}</div>
        <h3 class="tour-title">{{ current.title }}</h3>
        <p class="tour-desc">{{ current.desc }}</p>
        <div class="tour-dots">
          <span v-for="(s, i) in steps" :key="i" class="tour-dot" :class="{ on: i === index }"></span>
        </div>
        <div class="tour-actions">
          <button class="btn btn-ghost btn-sm" @click="skip">跳过</button>
          <div class="tour-nav">
            <button v-if="index > 0" class="btn btn-secondary btn-sm" @click="prev">上一步</button>
            <button class="btn btn-primary btn-sm" @click="next">
              {{ index === steps.length - 1 ? '完成' : '下一步' }}
            </button>
          </div>
        </div>
      </div>
    </div>
  </Teleport>
</template>

<script setup>
import { ref, computed, watch, onMounted, onBeforeUnmount, nextTick } from 'vue'
import { onboardingState, finishOnboarding } from '../composables/useOnboarding'

const steps = [
  { title: '先有一个项目', desc: '在左侧「项目列表」创建项目并上传源码（支持 zip），才能开始一次审查。' },
  { title: '发起审查任务', desc: '进入项目详情，点击「发起审查任务」，用一句话写下你想审查的目标。' },
  { title: '观察执行过程', desc: '运行页实时展示子任务、工具日志与结论；每条结论都绑定证据对象。' },
  { title: '查看证据化报告', desc: '核验通过的结论为正式结论；核验失败会降级为「假设」，需人工确认。' },
]
const index = ref(0)
const card = ref(null)
const active = computed(() => onboardingState.value === 'active')
const current = computed(() => steps[index.value])
let lastActive = null

function next() {
  if (index.value >= steps.length - 1) { finishOnboarding('done'); return }
  index.value += 1
}
function prev() { if (index.value > 0) index.value -= 1 }
function skip() { finishOnboarding('skipped') }

// P2-06：焦点陷阱——仅在弹窗内可聚焦元素之间循环 Tab，避免焦点落到遮罩后的页面元素
function focusables() {
  if (!card.value) return []
  return Array.from(
    card.value.querySelectorAll('button,[href],input,select,textarea,[tabindex]:not([tabindex="-1"])'),
  ).filter((el) => !el.disabled && el.offsetParent !== null)
}
function trapTab(e) {
  const list = focusables()
  if (!list.length) return
  const first = list[0]
  const last = list[list.length - 1]
  if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus() }
  else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus() }
}

function onKeydown(e) {
  if (!active.value) return
  if (e.key === 'Escape') { e.stopPropagation(); skip() }
  else if (e.key === 'Tab') trapTab(e)
  else if (e.key === 'ArrowRight') next()
  else if (e.key === 'ArrowLeft') prev()
}
watch(active, async (v) => {
  if (v) {
    index.value = 0
    lastActive = document.activeElement
    await nextTick()
    const list = focusables()
    ;(list[0] || card.value)?.focus?.()
  } else if (lastActive && typeof lastActive.focus === 'function') {
    lastActive.focus()
  }
})
onMounted(() => window.addEventListener('keydown', onKeydown, true))
onBeforeUnmount(() => window.removeEventListener('keydown', onKeydown, true))
</script>

<style scoped>
.tour-root { position: fixed; inset: 0; z-index: 3500; }
.tour-mask { position: absolute; inset: 0; background: rgba(0, 0, 0, 0.45); }
.tour-card {
  position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%);
  width: 460px; max-width: 92vw;
  background: var(--card-bg);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-overlay);
  padding: 26px 28px;
}
.tour-step { font-size: 12px; color: var(--primary); font-weight: 600; letter-spacing: 0.02em; }
.tour-title { font-size: var(--fs-title); font-weight: 700; color: var(--text-primary); margin: 8px 0 10px; }
.tour-desc { font-size: 14px; color: var(--text-secondary); line-height: 1.7; }
.tour-dots { display: flex; gap: 6px; margin: 18px 0; }
.tour-dot { width: 7px; height: 7px; border-radius: 50%; background: var(--border); transition: background var(--dur-2) var(--ease); }
.tour-dot.on { background: var(--primary); width: 20px; border-radius: 4px; }
.tour-actions { display: flex; align-items: center; justify-content: space-between; }
.tour-nav { display: flex; gap: 10px; }
</style>