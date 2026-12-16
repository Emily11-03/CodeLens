<!-- 代码思维流程笔记（P1 真实业务页）
  导入代码/文本或选择项目 → 任务监控 → 思维流程笔记
  展示：① 思维流程可视化（图片形式，可导出 PNG）② 结构化笔记预览 ③ 知识提纲 ④ 证据引用
  后端接口保持不变；导入的代码/文本随目标提交作为上下文，流程图由前端生成。
-->
<template>
  <div class="p1-page">
    <GenerationSourceBadge :source="result && result._source ? result._source : SOURCE_FALLBACK" />
    <div class="p1-header">
      <h1 class="page-title">代码思维流程笔记</h1>
      <p class="text-sub">导入代码 / 文本或选择项目，生成面向学习的执行流程笔记，以图片形式呈现思维流程，引用代码经独立证据核验。</p>
    </div>

    <div class="card">
      <div class="form-grid">
        <div class="field">
          <label class="aux-text">选择项目</label>
          <select v-model="projectId">
            <option value="">请选择项目</option>
            <option v-for="p in projects" :key="p.id" :value="p.id">{{ p.name }}{{ projStatus(p.id) ? '（' + projStatus(p.id) + '）' : '' }}</option>
          </select>
        </div>
        <div class="field grow">
          <label class="aux-text">分析目标（可选）</label>
          <input v-model="goal" placeholder="例如：梳理主流程执行顺序与关键知识点" />
        </div>
        <KnowledgeTagSelect v-model="refTags" />
        <div class="field field-full">
          <label class="aux-text">导入代码 / 文本（可选）</label>
          <textarea v-model="pasteText" rows="5" placeholder="粘贴代码或文本内容，例如：def main(): ..."></textarea>
        </div>
        <div class="field field-full">
          <label class="aux-text">上传代码 / 文本文件（可选）</label>
          <label
            class="dropzone"
            :class="{ 'dz-active': dragging }"
            @dragover.prevent="dragging = true"
            @dragleave.prevent="dragging = false"
            @drop.prevent="onDrop"
          >
            <input type="file" :accept="acceptTypes" style="display:none" @change="onFile" />
            <div class="dz-icon">⬆</div>
            <div class="dz-text">{{ uploadedName || '点击选择或拖拽代码 / 文本文件（.py / .js / .java / .txt / .md 等）' }}</div>
          </label>
        </div>
        <div class="field-full form-action">
          <button class="btn btn-primary" :class="{ 'is-loading': submitting }"
                  :disabled="submitting" @click="start">
            <span v-if="submitting" class="btn-spinner"></span>{{ submitting ? '生成中…' : '生成笔记' }}
          </button>
        </div>
      </div>
      <p v-if="error" class="err-text">{{ error }}</p>
    </div>

    <div class="card" v-if="taskId">
      <div class="card-title"><span class="title-bar"></span>任务执行监控</div>
      <TaskMonitor :task-id="taskId" @done="loadResult" />
    </div>

    <div class="card" v-if="result">
      <div class="flex-between">
        <div class="card-title"><span class="title-bar"></span>思维流程可视化（图片形式）</div>
      </div>
      <MindFlowChart :steps="flowSteps" :title="flowTitle" />
    </div>

    <div class="card" v-if="result">
      <div class="flex-between">
        <div class="card-title"><span class="title-bar"></span>笔记内容（结构化预览 / 可编辑）</div>
        <button class="btn btn-secondary btn-sm" :class="{ 'is-loading': exporting }" :disabled="exporting" @click="onExport">
          <span v-if="exporting" class="btn-spinner"></span>{{ exporting ? '导出中…' : '⬇ 导出完整笔记' }}
        </button>
      </div>
      <RichDoc v-model="noteEditable" storage-key="codelens_draft_mindnote" file-base="代码思维流程笔记" ext="md" :rows="12" />
      <div class="sub-title">知识提纲</div>
      <ol class="outline-list">
        <li v-for="(o, i) in (result.outline || [])" :key="i">{{ o }}</li>
      </ol>
      <div class="sub-title">证据引用</div>
      <EvidenceList :evidence-refs="result.evidence_refs || []" :task-id="taskId" />
    </div>

    <div class="card" v-if="!taskId && !result">
      <EmptyState icon="🧭" title="结果展示区" desc="导入代码或选择项目并提交后，将在此展示思维流程图（图片）、笔记、知识提纲与证据引用" />
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import api from '../api'
import TaskMonitor from '../components/TaskMonitor.vue'
import EvidenceList from '../components/EvidenceList.vue'
import KnowledgeTagSelect from '../components/KnowledgeTagSelect.vue'
import EmptyState from '../components/EmptyState.vue'
import GenerationSourceBadge from '../components/GenerationSourceBadge.vue'
import { SOURCE_FALLBACK } from '../config/capabilities'
import RichDoc from '../components/RichDoc.vue'
import MindFlowChart from '../components/MindFlowChart.vue'
import { useToast } from '../composables/useToast'
import { setBreadcrumb } from '../composables/useBreadcrumb'
import { exportNoteMarkdown } from '../utils/exportMarkdown'
import { buildMindFlowSteps } from '../utils/aiGenerators'
import { extractFileText, SUPPORTED_ACCEPT } from '../utils/fileParser'

const STATUS_LABEL = {
  queued: '排队中', running: '运行中', succeeded: '已完成',
  partial_success: '部分成功', failed: '失败', cancelled: '已取消',
}
const acceptTypes = SUPPORTED_ACCEPT
const toast = useToast()
const projects = ref([])
const tasks = ref([])
const projectId = ref('')
const goal = ref('')
const refTags = ref([])
const pasteText = ref('')
const uploadedName = ref('')
const dragging = ref(false)
const submitting = ref(false)
const error = ref('')
const taskId = ref('')
const result = ref(null)
const noteEditable = ref('')
const exporting = ref(false)

const flowSteps = computed(() => buildMindFlowSteps(
  result.value?.content || '',
  result.value?.outline || [],
  goal.value.trim(),
))
const flowTitle = computed(() => (goal.value.trim() ? goal.value.trim().slice(0, 24) : '代码思维流程笔记'))

function projStatus(pid) {
  const t = tasks.value.find(x => x.project_id === pid)
  return t ? (STATUS_LABEL[t.status] || t.status) : ''
}

onMounted(async () => {
  setBreadcrumb([{ label: '首页', to: '/' }, { label: '代码思维流程笔记' }])
  try {
    const [ps, ts] = await Promise.all([api.listProjects(), api.listTasks().catch(() => [])])
    projects.value = ps
    tasks.value = ts
    if (projects.value.length) projectId.value = projects.value[0].id
  } catch { /* 忽略 */ }
})

function onFile(e) { const f = e.target.files[0]; if (f) readFile(f) }
function onDrop(e) {
  dragging.value = false
  const f = e.dataTransfer.files[0]
  if (f) readFile(f)
}
async function readFile(f) {
  try {
    const text = await extractFileText(f)
    if (!text || !text.trim()) { toast.warning('未提取到可识别内容，请更换文件或粘贴代码'); return }
    pasteText.value = text
    uploadedName.value = f.name
    toast.success('已读取代码 / 文本：' + f.name)
  } catch (e) {
    toast.error(e.message || '文件解析失败')
  }
}

async function start() {
  if (submitting.value) return
  error.value = ''
  if (!projectId.value) { error.value = '请选择项目'; toast.warning('请选择项目'); return }
  submitting.value = true
  try {
    const t = await api.createMindNote(projectId.value, composeGoal())
    taskId.value = t.id
    toast.success('任务已发起，正在生成笔记…')
  } catch (e) {
    error.value = e.response?.data?.detail || String(e)
  } finally {
    submitting.value = false
  }
}

function onExport() {
  if (exporting.value) return
  exporting.value = true
  try {
    exportNoteMarkdown(result.value, taskId.value)
    setTimeout(() => {
      exporting.value = false
      toast.success('已导出 Markdown 笔记')
    }, 400)
  } catch {
    exporting.value = false
    toast.error('导出失败，请重试')
  }
}

function composeGoal() {
  const g = goal.value.trim()
  const tagPart = refTags.value.length ? `参考知识库标签：${refTags.value.join('、')}` : ''
  const codePart = pasteText.value.trim() ? `待分析代码 / 文本内容：${pasteText.value.trim().slice(0, 6000)}` : ''
  return [g, tagPart, codePart].filter(Boolean).join('；')
}

async function loadResult() {
  try {
    result.value = await api.getMindNote(taskId.value)
    noteEditable.value = result.value?.content || ''
  } catch { /* 任务未完成 */ }
}
</script>

<style scoped>
.p1-page { display: flex; flex-direction: column; gap: var(--section-gap); }
.p1-header { display: flex; flex-direction: column; gap: 6px; }
.form-grid { display: flex; align-items: flex-end; gap: var(--inner-gap); flex-wrap: wrap; }
.field { display: flex; flex-direction: column; gap: 6px; min-width: 180px; }
.field.grow { flex: 1; }
.field-full { width: 100%; }
.form-action { display: flex; align-items: center; gap: 14px; }
.dropzone {
  display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 6px;
  border: 1.5px dashed var(--border); border-radius: var(--radius-sm);
  padding: 18px; cursor: pointer; color: var(--text-secondary);
  background: var(--border-soft); transition: all 0.18s ease;
}
.dropzone:hover, .dropzone.dz-active { border-color: var(--primary); background: var(--primary-soft); color: var(--primary); }
.dz-icon { font-size: 20px; }
.dz-text { font-size: 13px; }
.sub-title { font-size: 16px; font-weight: 500; color: var(--text-primary); margin: 18px 0 10px; }
.outline-list { padding-left: 20px; font-size: 13.5px; color: var(--text-primary); line-height: 1.9; }
.err-text { color: var(--danger-strong); margin-top: 10px; font-size: 13px; }
</style>