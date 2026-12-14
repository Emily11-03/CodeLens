<!-- 全局搜索命令面板（F-05）：⌘/Ctrl+K 或点击顶栏搜索图标打开。
  聚合「项目 / 任务 / 知识库文档」三类结果，纯前端聚合（调用现有列表接口），键盘可达、Esc 关闭。
-->
<template>
  <Teleport to="body">
    <transition name="sp-fade">
      <div v-if="visible" class="sp-mask" @click.self="close">
        <div ref="boxRef" class="sp-box" role="dialog" aria-modal="true" aria-label="全局搜索" @keydown="onKeydown">
          <div class="sp-input-row">
            <AppIcon name="search" :size="18" />
            <input
              ref="inputRef"
              v-model="query"
              class="sp-input"
              placeholder="搜索项目 / 任务 / 知识库文档（↑↓ 选择，Enter 打开，Esc 关闭）"
              @keydown.down.prevent="move(1)"
              @keydown.up.prevent="move(-1)"
              @keydown.enter.prevent="openActive"
              @keydown.esc="close"
            />
            <kbd class="sp-kbd">Esc</kbd>
          </div>
          <div class="sp-results" v-if="query.trim()">
            <div v-if="!results.length" class="sp-empty">未找到匹配结果</div>
            <button
              v-for="(r, i) in results"
              :key="r.key"
              class="sp-item"
              :class="{ active: i === activeIndex }"
              @click="open(r)"
              @mouseenter="activeIndex = i"
            >
              <AppIcon :name="r.icon" :size="16" />
              <span class="sp-item-title">{{ r.title }}</span>
              <span class="sp-item-type">{{ r.typeLabel }}</span>
            </button>
          </div>
          <div v-else class="sp-hint">输入关键词开始搜索；数据来自你当前的本地工作台（项目 / 任务 / 知识库）。</div>
        </div>
      </div>
    </transition>
  </Teleport>
</template>

<script setup>
import { ref, computed, watch, nextTick, onMounted, onBeforeUnmount } from 'vue'
import { useRouter } from 'vue-router'
import api from '../api'
import AppIcon from './AppIcon.vue'
import { projectTarget, taskTarget, knowledgeTarget } from '../utils/searchNav'

const router = useRouter()
const visible = ref(false)
const query = ref('')
const activeIndex = ref(0)
const inputRef = ref(null)
const boxRef = ref(null)

// 焦点陷阱（P1-3）：Tab 焦点在面板内循环
function onKeydown(e) {
  if (e.key !== 'Tab' || !boxRef.value) return
  const focusables = Array.from(
    boxRef.value.querySelectorAll('input,button,[tabindex]:not([tabindex="-1"])')
  ).filter((el) => !el.disabled && el.offsetParent !== null)
  if (!focusables.length) return
  const first = focusables[0]
  const last = focusables[focusables.length - 1]
  if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus() }
  else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus() }
}
const results = ref([])
let searchTimer = null

// P2-10：走后端聚合搜索（含知识库内容检索），知识库命中精确跳到文档
async function runSearch() {
  const q = query.value.trim()
  if (!q) { results.value = []; return }
  try {
    const r = await api.globalSearch(q)
    const out = []
    ;(r.projects || []).forEach((p) => out.push({ key: 'p-' + p.id, type: 'project', typeLabel: '项目', icon: 'folder', title: p.name, to: projectTarget(p.id, { q }) }))
    ;(r.tasks || []).forEach((t) => out.push({ key: 't-' + t.id, type: 'task', typeLabel: '任务', icon: 'file-text', title: (t.goal || t.id).slice(0, 60), to: taskTarget(t.id, { q }) }))
    ;(r.documents || []).forEach((d) => out.push({ key: 'k-' + d.id, type: 'knowledge', typeLabel: '知识库', icon: 'lock', title: d.title || d.id, to: knowledgeTarget(d.id, d.title, q) }))
    results.value = out.slice(0, 20)
  } catch { results.value = [] }
}

watch(query, () => {
  activeIndex.value = 0
  if (searchTimer) clearTimeout(searchTimer)
  searchTimer = setTimeout(runSearch, 200)
})

function move(delta) {
  if (!results.value.length) return
  activeIndex.value = (activeIndex.value + delta + results.value.length) % results.value.length
}
function openActive() {
  const r = results.value[activeIndex.value]
  if (r) open(r)
}
function open(r) {
  close()
  router.push(r.to)
}
function close() { visible.value = false; query.value = '' }

async function show() {
  visible.value = true
  await nextTick()
  inputRef.value && inputRef.value.focus()
  if (query.value.trim()) runSearch()
}

function onGlobalKey(e) {
  if ((e.ctrlKey || e.metaKey) && String(e.key).toLowerCase() === 'k') {
    e.preventDefault()
    if (visible.value) close()
    else show()
  } else if (e.key === 'Escape' && visible.value) {
    close()
  }
}
function onOpenEvent() { show() }

onMounted(() => {
  window.addEventListener('keydown', onGlobalKey)
  window.addEventListener('codelens:open-search', onOpenEvent)
})
onBeforeUnmount(() => {
  window.removeEventListener('keydown', onGlobalKey)
  window.removeEventListener('codelens:open-search', onOpenEvent)
})

defineExpose({ show })
</script>

<style scoped>
.sp-mask { position: fixed; inset: 0; z-index: 3600; background: rgba(0, 0, 0, 0.4); display: flex; align-items: flex-start; justify-content: center; padding-top: 12vh; }
.sp-box { width: 620px; max-width: 92vw; background: var(--card-bg); border-radius: var(--radius-lg); box-shadow: var(--shadow-overlay); overflow: hidden; }
.sp-input-row { display: flex; align-items: center; gap: 10px; padding: 14px 18px; border-bottom: 1px solid var(--border); color: var(--text-secondary); }
.sp-input { flex: 1; border: none; outline: none; font-size: 15px; background: transparent; color: var(--text-primary); }
.sp-kbd { font-size: 11px; color: var(--text-secondary); border: 1px solid var(--border); border-radius: 5px; padding: 1px 6px; }
.sp-results { max-height: 50vh; overflow-y: auto; padding: 8px; }
.sp-item { display: flex; align-items: center; gap: 10px; width: 100%; text-align: left; border: none; background: transparent; cursor: pointer; padding: 10px 12px; border-radius: var(--radius-sm); color: var(--text-primary); font-size: 14px; }
.sp-item.active, .sp-item:hover { background: var(--primary-soft); }
.sp-item-title { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.sp-item-type { font-size: 11px; color: var(--text-secondary); background: var(--border-soft); padding: 2px 8px; border-radius: 10px; }
.sp-empty, .sp-hint { padding: 22px 18px; color: var(--text-secondary); font-size: 13px; text-align: center; }
.sp-fade-enter-active, .sp-fade-leave-active { transition: opacity var(--dur-2) var(--ease); }
.sp-fade-enter-from, .sp-fade-leave-to { opacity: 0; }
</style>