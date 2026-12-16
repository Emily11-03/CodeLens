<!-- 模块1：大模型提示词优化（通用）
  原始提示词 → 空/违规/歧义校验 → 正常则输出：原始、优化后、模型选型建议、推荐技能/插件、优化说明
  优化后内容提供在线编辑 + 暂存 + 智能文件名下载。后端零改动，前端规则引擎生成（不自动调用模型执行任务）。
-->
<template>
  <div class="p1-page">
    <GenerationSourceBadge source="local-rule" />
    <div class="p1-header">
      <h1 class="page-title">大模型提示词优化</h1>
      <p class="text-sub">分析提示词所属领域与任务类型，输出优化后的提示词，并给出适配该任务的模型选型建议、推荐技能与插件（仅建议，不自动执行任务）。</p>
    </div>

    <div class="card">
      <div class="form-grid">
        <div class="field">
          <label class="aux-text">关联项目（可选）</label>
          <select v-model="projectId">
            <option value="">不绑定项目</option>
            <option v-for="p in projects" :key="p.id" :value="p.id">{{ p.name }}{{ projStatus(p.id) ? '（' + projStatus(p.id) + '）' : '' }}</option>
          </select>
        </div>
        <KnowledgeTagSelect v-model="refTags" />
      </div>
      <div class="field block">
        <label class="aux-text">原始提示词</label>
        <textarea v-model="rawInput" rows="6" placeholder="粘贴需要优化的提示词，例如：帮我把这段代码改得更好一点"></textarea>
      </div>
      <div class="form-actions">
        <button class="btn btn-primary" :class="{ 'is-loading': optimizing }" :disabled="optimizing" @click="optimize">
          <span v-if="optimizing" class="btn-spinner"></span>{{ optimizing ? '优化中…' : '开始优化' }}
        </button>
        <button v-if="rawInput" class="btn btn-secondary" @click="reset">清空</button>
      </div>
      <p v-if="error" class="err-text">{{ error }}</p>
    </div>

    <!-- 澄清 -->
    <div class="card" v-if="clarifyList.length">
      <div class="card-title"><span class="title-bar"></span>需要补充信息（暂不生成）</div>
      <p class="text-sub">当前提示词含义较模糊 / 信息缺失，请补充以下内容后再优化，避免盲目猜测：</p>
      <ul class="hl-list"><li v-for="(q, i) in clarifyList" :key="i">{{ q }}</li></ul>
    </div>

    <!-- 拒绝 -->
    <div class="card" v-if="rejected">
      <div class="card-title"><span class="title-bar"></span>无法处理</div>
      <p class="err-text">该输入疑似包含违规内容，已拒绝处理，请提供合规的提示词内容。</p>
    </div>

    <!-- 结果：结构化分层 -->
    <div class="card" v-if="hasResult">
      <div class="flex-between">
        <div class="card-title"><span class="title-bar"></span>优化结果</div>
        <span class="domain-tag">领域：{{ meta.domain }} · 任务类型：{{ meta.taskType }}</span>
      </div>

      <div class="result-grid">
        <div class="result-col">
          <div class="col-title">原始提示词</div>
          <pre class="col-body">{{ original }}</pre>
        </div>
        <div class="result-col">
          <div class="col-title">模型选型建议</div>
          <ul class="mini-list">
            <li v-for="(m, i) in meta.models" :key="i"><b>{{ m.name }}</b>：{{ m.reason }}</li>
          </ul>
        </div>
      </div>

      <div class="block-title">优化后的提示词（可在线编辑 / 暂存 / 下载）</div>
      <DocumentEditor v-model="optimizedText" storage-key="codelens_draft_prompt" file-base="优化后提示词" ext="md" :rows="12" />

      <div class="result-grid two">
        <div class="result-col">
          <div class="col-title">推荐技能 Skills</div>
          <ul class="mini-list"><li v-for="(s, i) in meta.skills" :key="i">{{ s }}</li></ul>
        </div>
        <div class="result-col">
          <div class="col-title">推荐插件 Plugins</div>
          <ul class="mini-list"><li v-for="(p, i) in meta.plugins" :key="i">{{ p }}</li></ul>
        </div>
      </div>

      <div class="block-title">优化说明</div>
      <ul class="note-list"><li v-for="(n, i) in notes" :key="i">{{ n }}</li></ul>
    </div>

    <div class="card" v-if="!hasResult && !clarifyList.length && !rejected">
      <EmptyState icon="✨" title="优化结果展示区" desc="输入提示词并点击「开始优化」，将在此展示优化提示词、模型选型建议、技能/插件推荐与优化说明" />
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import api from '../api'
import KnowledgeTagSelect from '../components/KnowledgeTagSelect.vue'
import EmptyState from '../components/EmptyState.vue'
import GenerationSourceBadge from '../components/GenerationSourceBadge.vue'
import DocumentEditor from '../components/DocumentEditor.vue'
import { useToast } from '../composables/useToast'
import { setBreadcrumb } from '../composables/useBreadcrumb'
import { detectViolation, detectPromptAmbiguity, buildClarifyQuestions, optimizePrompt } from '../utils/aiGenerators'

const STATUS_LABEL = {
  queued: '排队中', running: '运行中', succeeded: '已完成',
  partial_success: '部分成功', failed: '失败', cancelled: '已取消',
}
const toast = useToast()
const projects = ref([])
const tasks = ref([])
const projectId = ref('')
const refTags = ref([])
const rawInput = ref('')
const optimizing = ref(false)
const error = ref('')
const original = ref('')
const optimizedText = ref('')
const notes = ref([])
const meta = ref({ domain: '', taskType: '', models: [], skills: [], plugins: [] })
const clarifyList = ref([])
const rejected = ref(false)

const hasResult = computed(() => !!optimizedText.value)

function projStatus(pid) {
  const t = tasks.value.find(x => x.project_id === pid)
  return t ? (STATUS_LABEL[t.status] || t.status) : ''
}

onMounted(async () => {
  setBreadcrumb([{ label: '首页', to: '/' }, { label: '大模型提示词优化' }])
  try {
    const [ps, ts] = await Promise.all([api.listProjects(), api.listTasks().catch(() => [])])
    projects.value = ps
    tasks.value = ts
  } catch { /* 忽略 */ }
})

function reset() {
  rawInput.value = ''
  original.value = ''
  optimizedText.value = ''
  notes.value = []
  meta.value = { domain: '', taskType: '', models: [], skills: [], plugins: [] }
  clarifyList.value = []
  rejected.value = false
  error.value = ''
}

function optimize() {
  error.value = ''
  clarifyList.value = []
  rejected.value = false
  optimizedText.value = ''
  const t = rawInput.value.trim()

  // ① 空 / 纯空白
  if (!t) {
    error.value = '请输入需要优化的提示词'
    toast.warning(error.value)
    return
  }
  // ③ 违规内容
  if (detectViolation(t)) {
    rejected.value = true
    toast.error('检测到违规内容，已拒绝处理')
    return
  }
  // ② 歧义 / 信息缺失 → 澄清，不脑补
  const amb = detectPromptAmbiguity(t)
  if (amb.ambiguous) {
    clarifyList.value = amb.missing.length ? amb.missing : buildClarifyQuestions()
    toast.info('信息不足，请补充后再优化')
    return
  }
  // ④ 正常：生成结构化结果
  optimizing.value = true
  setTimeout(() => {
    const opts = optimizePrompt(t, refTags.value)
    original.value = t
    optimizedText.value = opts.optimized
    notes.value = opts.notes
    meta.value = opts.meta
    optimizing.value = false
    toast.success('提示词已优化，可编辑 / 暂存 / 下载')
  }, 200)
}
</script>

<style scoped>
.p1-page { display: flex; flex-direction: column; gap: var(--section-gap); }
.p1-header { display: flex; flex-direction: column; gap: 6px; }
.form-grid { display: flex; align-items: flex-end; gap: var(--inner-gap); flex-wrap: wrap; }
.field { display: flex; flex-direction: column; gap: 6px; min-width: 200px; }
.field.block { margin-top: 12px; }
.form-actions { display: flex; gap: 10px; margin-top: 14px; }
.err-text { color: var(--danger-strong); font-size: 13px; margin-top: 10px; }
.hl-list { padding-left: 20px; color: var(--text-primary); font-size: 13.5px; line-height: 1.9; }
.domain-tag { font-size: 12px; color: var(--primary); background: var(--primary-soft); border-radius: 10px; padding: 3px 10px; }
.result-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: var(--inner-gap); margin-top: 8px; }
.result-grid.two { margin-top: 12px; }
@media (max-width: 900px) { .result-grid { grid-template-columns: 1fr; } }
.result-col { display: flex; flex-direction: column; gap: 8px; }
.col-title { font-size: 13px; font-weight: 600; color: var(--text-secondary); }
.col-body {
  background: var(--border-soft); border-radius: var(--radius-sm); padding: 12px;
  font-size: 12.5px; line-height: 1.7; white-space: pre-wrap; word-break: break-word;
  color: var(--text-primary); margin: 0; flex: 1;
}
.mini-list { padding-left: 18px; margin: 0; font-size: 13px; line-height: 1.8; color: var(--text-primary); }
.block-title { font-size: 13.5px; font-weight: 600; color: var(--text-secondary); margin: 16px 0 4px; }
.note-list { padding-left: 18px; margin: 0; font-size: 13px; line-height: 1.9; color: var(--text-primary); }
</style>