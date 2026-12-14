<!-- 统一富文本展示组件：结构化 Markdown 预览（主）+ 源码编辑（次级入口）
  用于所有产出文档/笔记的模块，确保成果以层次化、直观可读的富文本呈现，而非原始 Markdown 文本。
  约束：纯前端渲染与本地存储，不涉及后端。
  草稿恢复策略：仅当外部未提供内容时才从本地草稿恢复，避免旧草稿覆盖新生成结果；外部内容变化时自动更新本地草稿。
-->
<template>
  <div class="rich-doc">
    <div class="rd-toolbar">
      <div class="rd-tabs">
        <button class="rd-tab" :class="{ on: tab === 'preview' }" @click="tab = 'preview'">📖 结构化预览</button>
        <button class="rd-tab" :class="{ on: tab === 'source' }" @click="tab = 'source'">✎ 源码编辑</button>
      </div>
      <div class="rd-actions">
        <button class="btn btn-secondary btn-sm" @click="copyDoc">📋 复制</button>
        <button class="btn btn-secondary btn-sm" @click="stash">💾 暂存</button>
        <button class="btn btn-primary btn-sm" @click="downloadDoc">⬇ 下载</button>
      </div>
    </div>
    <div v-show="tab === 'preview'" class="markdown-body rd-preview" v-html="rendered"></div>
    <textarea
      v-show="tab === 'source'"
      v-model="draft"
      class="rd-textarea"
      :rows="rows"
      @input="onInput"
    ></textarea>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { renderMarkdown } from '../utils/markdown'
import { copyText } from '../utils/clipboard'
import { smartFileName, downloadText } from '../utils/download'
import { useToast } from '../composables/useToast'

const props = defineProps({
  modelValue: { type: String, default: '' },
  storageKey: { type: String, default: '' },
  fileBase: { type: String, default: 'document' },
  ext: { type: String, default: 'md' },
  rows: { type: Number, default: 14 },
})
const emit = defineEmits(['update:modelValue'])
const toast = useToast()

const tab = ref('preview')
const draft = ref(props.modelValue || '')
const rendered = computed(() => renderMarkdown(draft.value))
let saveTimer = null

// 安全恢复：仅当外部未提供内容时才从本地草稿恢复，避免覆盖新生成结果
onMounted(() => {
  if (!props.storageKey || props.modelValue) return
  try {
    const saved = localStorage.getItem(props.storageKey)
    if (saved != null && saved !== '') {
      draft.value = saved
      emit('update:modelValue', saved)
      toast.info('已恢复上次暂存的草稿')
    }
  } catch { /* ignore */ }
})

watch(() => props.modelValue, (v) => {
  if (v !== draft.value) {
    draft.value = v || ''
    persist(v || '')
  }
})

function persist(value) {
  if (!props.storageKey) return
  try { localStorage.setItem(props.storageKey, value) } catch { /* ignore */ }
}

function onInput() {
  emit('update:modelValue', draft.value)
  if (!props.storageKey) return
  clearTimeout(saveTimer)
  saveTimer = setTimeout(() => persist(draft.value), 300)
}

function stash() {
  persist(draft.value)
  toast.success('已本地暂存当前内容')
}

async function copyDoc() {
  const ok = await copyText(draft.value)
  if (ok) toast.success('已复制内容')
  else toast.error('复制失败，请手动选择复制')
}

function downloadDoc() {
  const name = smartFileName(props.fileBase, draft.value, props.ext)
  downloadText(name, draft.value, props.ext)
  toast.success('已下载：' + name)
}
</script>

<style scoped>
.rich-doc { display: flex; flex-direction: column; gap: 10px; margin-top: 6px; }
.rd-toolbar { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; }
.rd-tabs { display: flex; gap: 6px; }
.rd-tab {
  border: 1px solid var(--border); background: var(--card-bg); color: var(--text-secondary);
  border-radius: var(--radius-sm); padding: 6px 14px; font-size: 13px; cursor: pointer; transition: all .18s ease;
}
.rd-tab:hover { border-color: var(--primary-light); }
.rd-tab.on { border-color: var(--primary); background: var(--primary-soft); color: var(--primary); font-weight: 600; }
.rd-actions { display: flex; gap: 8px; flex-wrap: wrap; }
.rd-preview {
  border: 1px solid var(--border); border-radius: var(--radius-sm); padding: 18px 22px;
  background: var(--card-bg); min-height: 120px; max-height: 640px; overflow-y: auto;
}
.rd-textarea {
  width: 100%; border: 1px solid var(--border); border-radius: var(--radius-sm);
  padding: 12px; font-size: 13px; line-height: 1.7; color: var(--text-primary);
  background: var(--card-bg); font-family: inherit; resize: vertical; min-height: 160px;
}
.rd-textarea:focus { outline: none; border-color: var(--primary); box-shadow: 0 0 0 3px rgba(15, 113, 102, 0.12); }
/* 富文本层级样式 */
.rd-preview :deep(.md-h) { margin: 18px 0 10px; font-weight: 600; color: var(--text-primary); line-height: 1.4; }
.rd-preview :deep(h1) { font-size: 21px; padding-bottom: 8px; border-bottom: 2px solid var(--primary-soft); }
.rd-preview :deep(h2) {
  font-size: 17px; padding: 6px 0 6px 10px; border-left: 4px solid var(--primary);
  background: var(--primary-soft); border-radius: 4px;
}
.rd-preview :deep(h3) { font-size: 15px; color: var(--primary); }
.rd-preview :deep(h4), .rd-preview :deep(h5), .rd-preview :deep(h6) { font-size: 14px; color: var(--text-primary); }
.rd-preview :deep(.md-p) { margin: 8px 0; line-height: 1.8; font-size: 14px; color: var(--text-primary); }
.rd-preview :deep(.md-ul), .rd-preview :deep(.md-ol) { padding-left: 24px; margin: 8px 0; }
.rd-preview :deep(li) { line-height: 1.9; font-size: 14px; color: var(--text-primary); }
.rd-preview :deep(.md-quote) {
  margin: 10px 0; padding: 8px 14px; border-left: 3px solid var(--primary-light);
  background: var(--border-soft); border-radius: 4px; color: var(--text-secondary);
}
.rd-preview :deep(.md-quote-p) { margin: 4px 0; font-size: 13px; }
.rd-preview :deep(.md-pre) {
  background: var(--border-soft); border-radius: var(--radius-sm); padding: 12px;
  overflow-x: auto; white-space: pre-wrap; font-size: 12.5px; line-height: 1.6;
}
.rd-preview :deep(code) { background: var(--border-soft); border-radius: 4px; padding: 1px 5px; font-size: 12.5px; }
</style>