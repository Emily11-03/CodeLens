<!-- 实验文档知识提纲（P1 真实业务页 · 修复版）
  上传完整实验文档（.docx / .pptx / .pdf / 文本）→ 前端基于全文定向召回【7 小节提纲 + 知识点清单 + 行号证据绑定】。
  UI：宽屏自适应展示；小节卡片默认展开、长小节可折叠；新增「完整文档」富文本视图（标题/列表/表格/引用块完整渲染，
      表格自动换行、长表横向滚动、长文档纵向滚动不截断）。
  说明：后端接口保持不变；上传文档时用前端规则引擎基于完整全文生成；未上传文档但选项目时，仍走原后端任务链路兜底。
-->
<template>
  <div class="p1-page">
    <GenerationSourceBadge :source="currentSource" />
    <div class="p1-header">
      <h1 class="page-title">实验文档知识提纲</h1>
      <p class="text-sub">导入完整实验文档（.docx / .pptx / .pdf / 文本），生成结构化 7 小节提纲、知识点清单与证据引用绑定。</p>
    </div>

    <div class="card">
      <div class="form-grid">
        <div class="field">
          <label class="aux-text">选择项目（可选）</label>
          <select v-model="projectId">
            <option value="">不绑定项目</option>
            <option v-for="p in projects" :key="p.id" :value="p.id">{{ p.name }}{{ projStatus(p.id) ? '（' + projStatus(p.id) + '）' : '' }}</option>
          </select>
        </div>
        <div class="field grow">
          <label class="aux-text">分析目标（可选）</label>
          <input v-model="goal" placeholder="例如：生成实验一到实验三的知识提纲" />
        </div>
        <KnowledgeTagSelect v-model="refTags" />
        <div class="field field-full">
          <label class="aux-text">上传实验文档</label>
          <label
            class="dropzone"
            :class="{ 'dz-active': dragging }"
            @dragover.prevent="dragging = true"
            @dragleave.prevent="dragging = false"
            @drop.prevent="onDrop"
          >
            <input type="file" :accept="acceptTypes" style="display:none" @change="onFile" />
            <div class="dz-icon">⬆</div>
            <div class="dz-text">{{ file ? file.name : '点击选择或拖拽实验文档（.docx / .pptx / .pdf / 文本）' }}</div>
          </label>
          <p class="hint-text">提示：请上传完整文档全文（图片版/扫描 PDF 需先 OCR）。全部内容仅来源于该文档。</p>
        </div>
        <div class="field-full form-action">
          <button class="btn btn-primary" :class="{ 'is-loading': submitting }"
                  :disabled="submitting" @click="start">
            <span v-if="submitting" class="btn-spinner"></span>{{ submitting ? '生成中…' : '生成提纲' }}
          </button>
          <button v-if="model" class="btn btn-secondary" @click="reset">清空</button>
          <p v-if="error" class="err-text">{{ error }}</p>
        </div>
      </div>
    </div>

    <div class="card" v-if="taskId">
      <div class="card-title"><span class="title-bar"></span>任务执行监控</div>
      <TaskMonitor :task-id="taskId" @done="loadResult" />
    </div>

    <div class="card result-card" v-if="model">
      <div class="flex-between">
        <div class="card-title">
          <span class="title-bar"></span>实验知识提纲（结构化 7 小节）
          <span v-if="model.fileName" class="tag tag-muted">{{ model.fileName }}<template v-if="model.totalLines"> · {{ model.totalLines }} 行</template></span>
        </div>
        <div class="result-actions">
          <div class="doc-tabs">
            <button class="doc-tab" :class="{ on: tab === 'cards' }" @click="tab = 'cards'">结构化卡片</button>
            <button class="doc-tab" :class="{ on: tab === 'doc' }" @click="tab = 'doc'">完整文档</button>
          </div>
          <button class="btn btn-secondary btn-sm" @click="expandAll = !expandAll">{{ expandAll ? '折叠全部' : '展开全部' }}</button>
          <button class="btn btn-secondary btn-sm" @click="onExport">⬇ 导出 Markdown</button>
        </div>
      </div>

      <!-- 视图一：结构化卡片（宽屏单列，长小节可折叠） -->
      <div v-show="tab === 'cards'" class="outline-sections">
        <details v-for="sec in model.sections" :key="sec.key" class="outline-sec" :open="expandAll || sec.items.length <= 6">
          <summary class="sec-title">
            <span class="sec-dot"></span>{{ sec.title }}
            <span class="sec-count">{{ sec.items.length }} 条</span>
          </summary>
          <ul class="sec-items">
            <li v-for="(it, i) in sec.items" :key="i" :class="{ 'item-missing': it.missing }">
              <span>{{ it.text }}</span>
              <span v-if="it.line" class="ln-tag">L{{ it.line }}</span>
            </li>
          </ul>
        </details>
      </div>

      <!-- 视图二：完整文档（Markdown 富文本，宽屏、表格换行/横向滚动、纵向滚动不截断） -->
      <div v-show="tab === 'doc'" class="doc-html markdown-body" v-html="docHtml"></div>

      <template v-if="tab === 'cards'">
        <div class="sub-title">知识点清单</div>
        <div class="kp-list">
          <div v-for="(k, i) in model.knowledgePoints" :key="i" class="kp-item" :class="{ 'item-missing': k.missing }">
            <span>{{ k.point }}</span>
            <span v-if="k.line" class="tag tag-ok">L{{ k.line }}</span>
          </div>
        </div>

        <div class="sub-title">证据引用</div>
        <EvidenceList :evidence-refs="model.evidence_refs || []" :task-id="taskId" />
      </template>
    </div>

    <div class="card" v-if="!model && !taskId">
      <EmptyState icon="📚" title="结果展示区" desc="上传实验文档后，将在此展示 7 小节结构化提纲、知识点清单与证据引用绑定" />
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
import { useToast } from '../composables/useToast'
import { setBreadcrumb } from '../composables/useBreadcrumb'
import { renderMarkdown } from '../utils/markdown'
import { splitOutlineIntoSections } from '../utils/aiGenerators'
import { buildExpOutline, buildExpOutlineMarkdown } from '../utils/expOutlineEngine'
import { extractFileText, SUPPORTED_ACCEPT } from '../utils/fileParser'
import { smartFileName, downloadText } from '../utils/download'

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
const file = ref(null)
const uploadedText = ref('')
const dragging = ref(false)
const submitting = ref(false)
const error = ref('')
const taskId = ref('')
const model = ref(null)
const tab = ref('cards')
const expandAll = ref(false)

const docHtml = computed(() => (model.value ? renderMarkdown(buildExpOutlineMarkdown(model.value)) : ''))

// 生成来源单一数据源（P1-03 / P2-04）：有结果以引擎/接口来源为准；无结果兜底为降级模拟，
// 绝不兜底为「真实平台」（与同组页面一致）。上传文档→local-rule；后端任务→backend-task/degrade。
const currentSource = computed(() => (model.value && model.value._source) || SOURCE_FALLBACK)

function projStatus(pid) {
  const t = tasks.value.find(x => x.project_id === pid)
  return t ? (STATUS_LABEL[t.status] || t.status) : ''
}

onMounted(async () => {
  setBreadcrumb([{ label: '首页', to: '/' }, { label: '实验文档知识提纲' }])
  try {
    const [ps, ts] = await Promise.all([api.listProjects(), api.listTasks().catch(() => [])])
    projects.value = ps
    tasks.value = ts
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
    if (!text || !text.trim()) { toast.warning('未提取到可识别文本，请更换文件'); return }
    file.value = f
    uploadedText.value = text
    toast.success('已读取实验文档：' + f.name)
  } catch (e) {
    toast.error(e.message || '文件解析失败')
  }
}

function reset() {
  uploadedText.value = ''
  file.value = null
  model.value = null
  taskId.value = ''
  error.value = ''
}

async function start() {
  if (submitting.value) return
  error.value = ''
  if (uploadedText.value.trim()) {
    submitting.value = true
    setTimeout(() => {
      model.value = buildExpOutline(uploadedText.value, { fileName: file.value?.name || '实验文档' })
      model.value._source = 'local-rule'
      submitting.value = false
      tab.value = 'cards'
      toast.success('已基于文档全文生成实验提纲')
    }, 150)
    return
  }
  if (!projectId.value) {
    error.value = '请上传实验文档，或选择项目以从项目代码生成提纲'
    toast.warning(error.value)
    return
  }
  submitting.value = true
  try {
    const t = await api.createExpOutline(projectId.value, composeGoal(), file.value)
    taskId.value = t.id
    toast.success('任务已发起，正在生成提纲…')
  } catch (e) {
    error.value = e.response?.data?.detail || String(e)
  } finally {
    submitting.value = false
  }
}

async function loadResult() {
  try {
    const r = await api.getExpOutline(taskId.value)
    const secs = splitOutlineIntoSections(r.outline_content || '')
    model.value = {
      sections: secs.map(s => ({ key: s.key, title: s.title, items: (s.items || []).map(t => ({ text: t, line: 0 })) })),
      knowledgePoints: (r.knowledge_points || []).map(p => ({ point: p.point, evidence_id: p.evidence_id, line: 0 })),
      evidence_refs: r.evidence_refs || [],
      fileName: '',
      totalLines: 0,
    }
    model.value._source = r._source || (r.data_source === 'live' ? 'backend-task' : 'degrade')
    tab.value = 'cards'
  } catch { /* 未完成 */ }
}

function composeGoal() {
  const g = goal.value.trim()
  const tagPart = refTags.value.length ? `参考知识库标签：${refTags.value.join('、')}` : ''
  return [g, tagPart].filter(Boolean).join('；')
}

function onExport() {
  if (!model.value) return
  const md = buildExpOutlineMarkdown(model.value)
  const name = smartFileName('实验知识提纲', md, 'md')
  downloadText(name, md, 'md')
  toast.success('已导出 Markdown 提纲：' + name)
}
</script>

<style scoped>
.p1-page { display: flex; flex-direction: column; gap: var(--section-gap); width: 100%; }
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
.hint-text { font-size: 12px; color: var(--text-secondary); margin: 0; }
.result-card { padding-left: 40px; padding-right: 40px; }
.result-actions { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.doc-tabs { display: flex; gap: 6px; }
.doc-tab { border: 1px solid var(--border); background: var(--card-bg); color: var(--text-secondary); border-radius: var(--radius-sm); padding: 5px 12px; font-size: 13px; cursor: pointer; }
.doc-tab.on { border-color: var(--primary); background: var(--primary-soft); color: var(--primary); font-weight: 600; }
.sub-title { font-size: 16px; font-weight: 500; color: var(--text-primary); margin: 18px 0 10px; }

/* 结构化卡片：宽屏单列，长文本自然换行不截断 */
.outline-sections { display: flex; flex-direction: column; gap: 14px; margin-top: 10px; }
.outline-sec { border: 1px solid var(--border); border-radius: var(--radius-sm); padding: 16px 22px; background: var(--card-bg); }
.sec-title { display: flex; align-items: center; gap: 8px; font-size: 15px; font-weight: 600; color: var(--primary); cursor: pointer; list-style: none; }
.sec-title::-webkit-details-marker { display: none; }
.sec-title::before { content: '▸'; color: var(--primary); transition: transform .15s ease; }
details[open] > .sec-title::before { transform: rotate(90deg); }
.sec-dot { width: 8px; height: 8px; border-radius: 50%; background: var(--primary); display: inline-block; }
.sec-count { font-size: 12px; font-weight: 400; color: var(--text-secondary); }
.sec-items { padding-left: 20px; margin: 10px 0 0; }
.sec-items li { font-size: 13.5px; line-height: 1.9; color: var(--text-primary); word-break: break-word; white-space: normal; }
.ln-tag { margin-left: 8px; font-size: 11px; color: var(--text-secondary); background: var(--border-soft); border-radius: 4px; padding: 0 5px; }
.item-missing { color: var(--text-secondary); font-style: italic; }
.kp-list { display: flex; flex-direction: column; gap: 8px; }
.kp-item { display: flex; align-items: center; justify-content: space-between; gap: 10px; padding: 10px 12px; border: 1px solid var(--border); border-radius: var(--radius-sm); font-size: 13.5px; }

/* 完整文档富文本：宽屏、纵向滚动不截断、表格自动换行/横向滚动 */
.doc-html { margin-top: 12px; max-height: 78vh; overflow-y: auto; overflow-x: hidden; font-size: 14px; line-height: 1.85; color: var(--text-primary); word-break: break-word; }
.doc-html :deep(.md-h) { margin: 18px 0 10px; font-weight: 600; }
.doc-html :deep(h1) { font-size: 22px; padding-bottom: 8px; border-bottom: 2px solid var(--primary-soft); }
.doc-html :deep(h2) { font-size: 18px; padding: 6px 0 6px 10px; border-left: 4px solid var(--primary); background: var(--primary-soft); border-radius: 4px; }
.doc-html :deep(h3) { font-size: 15.5px; color: var(--primary); }
.doc-html :deep(.md-p) { margin: 8px 0; }
.doc-html :deep(.md-ul), .doc-html :deep(.md-ol) { padding-left: 22px; margin: 8px 0; }
.doc-html :deep(li) { line-height: 1.9; }
.doc-html :deep(.md-quote) { margin: 10px 0; padding: 8px 14px; border-left: 3px solid var(--primary); background: var(--border-soft); border-radius: 4px; color: var(--text-secondary); }
.doc-html :deep(.md-quote-p) { margin: 4px 0; }
.doc-html :deep(.md-pre) { background: var(--border-soft); border-radius: var(--radius-sm); padding: 12px; overflow-x: auto; white-space: pre-wrap; font-size: 12.5px; }
.doc-html :deep(code) { background: var(--border-soft); border-radius: 4px; padding: 1px 5px; font-size: 12.5px; }
.doc-html :deep(.md-table-wrap) { overflow-x: auto; margin: 12px 0; }
.doc-html :deep(.md-table) { border-collapse: collapse; width: 100%; min-width: 480px; }
.doc-html :deep(.md-table th), .doc-html :deep(.md-table td) { border: 1px solid var(--border); padding: 8px 12px; text-align: left; vertical-align: top; white-space: normal; word-break: break-word; }
.doc-html :deep(.md-table th) { background: var(--primary-soft); color: var(--primary); font-weight: 600; }
.err-text { color: var(--danger-strong); font-size: 13px; }
</style>