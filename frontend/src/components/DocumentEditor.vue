<!-- 统一文档编辑组件：在线编辑 + 本地暂存（自动/手动）+ 智能文件名下载 + 复制
  用于所有产生文档/长文本输出的模块（课件、报告检阅、SRS、设计、笔记、提示词优化等）
  约束：仅前端展示与本地存储，不涉及后端。
-->
<template>
  <div class="doc-editor">
    <div class="de-toolbar">
      <span class="de-hint">✎ 在线编辑区（编辑内容自动本地暂存，刷新不丢失）</span>
      <div class="de-actions">
        <button class="btn btn-secondary btn-sm" @click="copyDoc">📋 复制</button>
        <button class="btn btn-secondary btn-sm" @click="stash">💾 暂存</button>
        <button class="btn btn-primary btn-sm" @click="downloadDoc">⬇ 下载</button>
      </div>
    </div>
    <textarea v-model="draft" :rows="rows" class="de-textarea" @input="onInput"></textarea>
  </div>
</template>

<script setup>
import { ref, watch, onMounted } from 'vue'
import { useToast } from '../composables/useToast'
import { copyText } from '../utils/clipboard'
import { smartFileName, downloadText } from '../utils/download'

const props = defineProps({
  modelValue: { type: String, default: '' },
  storageKey: { type: String, default: '' },
  fileBase: { type: String, default: 'document' },
  ext: { type: String, default: 'md' },
  rows: { type: Number, default: 10 },
})
const emit = defineEmits(['update:modelValue'])
const toast = useToast()

const draft = ref(props.modelValue || '')
let saveTimer = null

// 父组件更新内容（如重新生成）时同步到编辑区，并保存为最新草稿
watch(() => props.modelValue, (v) => {
  if (v !== draft.value) {
    draft.value = v || ''
    persist(v || '')
  }
})

// 进入时恢复本地暂存的草稿（刷新不丢失）
onMounted(() => {
  if (!props.storageKey) return
  try {
    const saved = localStorage.getItem(props.storageKey)
    if (saved != null && saved !== '') {
      draft.value = saved
      emit('update:modelValue', saved)
      toast.info('已恢复上次暂存的草稿')
    }
  } catch { /* ignore */ }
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
.doc-editor { display: flex; flex-direction: column; gap: 8px; margin-top: 10px; }
.de-toolbar { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; }
.de-hint { font-size: 12px; color: var(--text-secondary); }
.de-actions { display: flex; gap: 8px; flex-wrap: wrap; }
.de-textarea {
  width: 100%;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 12px;
  font-size: 13px;
  line-height: 1.7;
  color: var(--text-primary);
  background: var(--card-bg);
  font-family: inherit;
  resize: vertical;
  min-height: 160px;
}
.de-textarea:focus {
  outline: none;
  border-color: var(--primary);
  box-shadow: 0 0 0 3px rgba(15, 113, 102, 0.12);
}
</style>