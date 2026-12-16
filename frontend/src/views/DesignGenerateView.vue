<!-- 模块3：概要设计 + 详细设计生成（在职开发者专属）
  输入：手动粘贴 SRS 或从 SRS 页携带；绑定项目 / 引用知识库规范 / 环境约束
  输出：概要设计 + 详细设计；在线编辑 + 暂存 + 智能文件名下载；残缺 SRS 拒绝生成
-->
<template>
  <div class="p1-page">
    <GenerationSourceBadge source="local-rule" />
    <div class="p1-header">
      <h1 class="page-title">概要&详细设计生成</h1>
      <p class="text-sub">基于 SRS 需求文档生成概要设计（架构方案、模块划分、技术选型）与详细设计（接口、数据结构、流程、异常处理、运行环境约束）。</p>
    </div>

    <div class="card">
      <div class="form-grid">
        <div class="field">
          <label class="aux-text">绑定项目（可选）</label>
          <select v-model="projectId">
            <option value="">不绑定项目</option>
            <option v-for="p in projects" :key="p.id" :value="p.id">{{ p.name }}{{ projStatus(p.id) ? '（' + projStatus(p.id) + '）' : '' }}</option>
          </select>
        </div>
        <KnowledgeTagSelect v-model="refTags" />
        <div class="field">
          <label class="aux-text">环境 / 技术约束（可选）</label>
          <input v-model="env" placeholder="例如：Vue3 + FastAPI + SQLite" />
        </div>
        <div class="field field-full">
          <label class="aux-text">SRS 需求文档</label>
          <div v-if="fromCarry" class="carry-hint">✓ 已从「SRS 生成」页面携带需求内容，可直接生成或修改。</div>
          <textarea v-model="srsText" rows="8" placeholder="粘贴 SRS 文档内容，或从 SRS 生成页点击「基于这份 SRS 生成设计文档」自动携带"></textarea>
        </div>
        <div class="field-full form-action">
          <button class="btn btn-primary" :class="{ 'is-loading': generating }" :disabled="generating" @click="generate">
            <span v-if="generating" class="btn-spinner"></span>{{ generating ? '生成中…' : '生成设计文档' }}
          </button>
          <button class="btn btn-secondary" @click="backToSrs">← 返回修改 SRS</button>
          <p v-if="error" class="err-text">{{ error }}</p>
        </div>
      </div>
    </div>

    <!-- 缺失项（拒绝生成） -->
    <div class="card" v-if="clarifyList.length">
      <div class="card-title"><span class="title-bar"></span>SRS 信息残缺（暂不生成）</div>
      <p class="text-sub">SRS 信息不完整，为避免产出不完整的设计文档，请补全以下项后再生成：</p>
      <ul class="hl-list"><li v-for="(m, i) in clarifyList" :key="i">{{ m }}</li></ul>
    </div>

    <!-- 设计结果 -->
    <div class="card" v-if="designText">
      <div class="flex-between">
        <div class="card-title"><span class="title-bar"></span>设计文档（预览 + 在线编辑）</div>
        <div class="result-actions">
          <button class="btn btn-secondary btn-sm" @click="backToSrs">← 返回修改 SRS</button>
        </div>
      </div>
      <div class="tab-bar">
        <button class="tab-btn" :class="{ on: viewMode === 'preview' }" @click="viewMode = 'preview'">预览</button>
        <button class="tab-btn" :class="{ on: viewMode === 'edit' }" @click="viewMode = 'edit'">编辑</button>
      </div>
      <div v-show="viewMode === 'preview'" class="markdown-body" v-html="rendered"></div>
      <DocumentEditor v-show="viewMode === 'edit'" v-model="designText" storage-key="codelens_draft_design" file-base="概要详细设计文档" ext="md" :rows="12" />
    </div>

    <div class="card" v-if="!designText && !clarifyList.length">
      <EmptyState icon="🧩" title="设计文档展示区" desc="粘贴或带入 SRS 后点击生成，将在此展示概要设计与详细设计，可在线编辑、暂存、下载" />
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import api from '../api'
import KnowledgeTagSelect from '../components/KnowledgeTagSelect.vue'
import EmptyState from '../components/EmptyState.vue'
import GenerationSourceBadge from '../components/GenerationSourceBadge.vue'
import DocumentEditor from '../components/DocumentEditor.vue'
import { useToast } from '../composables/useToast'
import { setBreadcrumb } from '../composables/useBreadcrumb'
import { renderMarkdown } from '../utils/markdown'
import { analyzeDesignMissing, generateDesign } from '../utils/aiGenerators'

const STATUS_LABEL = {
  queued: '排队中', running: '运行中', succeeded: '已完成',
  partial_success: '部分成功', failed: '失败', cancelled: '已取消',
}
const router = useRouter()
const toast = useToast()
const projects = ref([])
const tasks = ref([])
const projectId = ref('')
const refTags = ref([])
const env = ref('')
const srsText = ref('')
const generating = ref(false)
const error = ref('')
const designText = ref('')
const clarifyList = ref([])
const fromCarry = ref(false)
const viewMode = ref('preview') // V-06：预览 / 编辑 切换，避免同屏重复拥挤

const rendered = computed(() => renderMarkdown(designText.value))
const projectName = computed(() => projects.value.find(p => p.id === projectId.value)?.name || '')

function projStatus(pid) {
  const t = tasks.value.find(x => x.project_id === pid)
  return t ? (STATUS_LABEL[t.status] || t.status) : ''
}

onMounted(async () => {
  setBreadcrumb([{ label: '首页', to: '/' }, { label: '概要&详细设计生成' }])
  try {
    const draft = sessionStorage.getItem('codelens_srs_draft')
    if (draft) { srsText.value = draft; fromCarry.value = true }
    const meta = JSON.parse(sessionStorage.getItem('codelens_srs_meta') || 'null')
    if (meta) {
      if (meta.projectId) projectId.value = meta.projectId
      if (meta.tags) refTags.value = meta.tags
    }
  } catch { /* ignore */ }
  try {
    const [ps, ts] = await Promise.all([api.listProjects(), api.listTasks().catch(() => [])])
    projects.value = ps
    tasks.value = ts
  } catch { /* 忽略 */ }
})

function generate() {
  error.value = ''
  clarifyList.value = []
  const t = srsText.value.trim()
  if (!t) {
    error.value = '请输入或带入 SRS 文档内容'
    toast.warning(error.value)
    return
  }
  const missing = analyzeDesignMissing(t)
  if (missing.length) {
    clarifyList.value = missing
    toast.info('SRS 信息残缺，请补全后再生成设计')
    return
  }
  generating.value = true
  setTimeout(() => {
    designText.value = generateDesign(t, { project: projectName.value, tags: refTags.value, env: env.value })
    generating.value = false
    toast.success('设计文档已生成')
  }, 200)
}

function backToSrs() {
  try { sessionStorage.setItem('codelens_srs_draft', srsText.value) } catch { /* ignore */ }
  router.push('/srs-generate')
}
</script>

<style scoped>
.p1-page { display: flex; flex-direction: column; gap: var(--section-gap); }
.p1-header { display: flex; flex-direction: column; gap: 6px; }
.form-grid { display: flex; align-items: flex-end; gap: var(--inner-gap); flex-wrap: wrap; }
.field { display: flex; flex-direction: column; gap: 6px; min-width: 200px; }
.field-full { width: 100%; }
.form-action { display: flex; align-items: center; gap: 10px; }
.carry-hint { font-size: 12px; color: var(--primary); background: var(--primary-soft); border: 1px solid var(--primary-light); border-radius: var(--radius-sm); padding: 6px 10px; }
.result-actions { display: flex; gap: 8px; flex-wrap: wrap; }
.err-text { color: var(--danger-strong); font-size: 13px; }
.hl-list { padding-left: 20px; color: var(--text-primary); font-size: 13.5px; line-height: 1.9; }
.markdown-body { font-size: 14px; line-height: 1.8; color: var(--text-primary); word-break: break-word; margin-top: 8px; }
.markdown-body :deep(.md-h) { margin: 14px 0 8px; font-weight: 600; }
.markdown-body :deep(h1) { font-size: 20px; }
.markdown-body :deep(h2) { font-size: 17px; }
.markdown-body :deep(h3) { font-size: 15px; }
.markdown-body :deep(.md-p) { margin: 8px 0; }
.markdown-body :deep(.md-ul) { padding-left: 20px; margin: 8px 0; }
.markdown-body :deep(.md-pre) { background: var(--border-soft); border-radius: var(--radius-sm); padding: 12px; overflow-x: auto; white-space: pre-wrap; }
.markdown-body :deep(code) { background: var(--border-soft); border-radius: 4px; padding: 1px 5px; font-size: 12.5px; }
.tab-bar { display: inline-flex; gap: 4px; margin: 10px 0; border-bottom: 1px solid var(--border); }
.tab-btn { background: none; border: none; cursor: pointer; padding: 8px 16px; font-size: 14px; color: var(--text-secondary); border-bottom: 2px solid transparent; }
.tab-btn.on { color: var(--primary); border-bottom-color: var(--primary); font-weight: 600; }
</style>