<!-- 项目风险预测（P1 真实业务页）
  选择项目 → 任务监控 → 风险预测结果（综合等级 + 每项风险详细说明描述版）
  后端接口保持不变；详细描述（成因 / 影响 / 触发条件 / 缓解建议）由前端规则引擎补充。
-->
<template>
  <div class="p1-page">
    <GenerationSourceBadge :source="result && result._source ? result._source : SOURCE_FALLBACK" />
    <div class="p1-header">
      <h1 class="page-title">项目风险预测</h1>
      <p class="text-sub">结合项目代码与私有知识库，做业务层面风险识别，输出详细说明描述版风险报告，引用代码经证据核验。</p>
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
          <label class="aux-text">预测目标（可选）</label>
          <input v-model="goal" placeholder="例如：识别部署与权限相关潜在风险" />
        </div>
        <KnowledgeTagSelect v-model="refTags" />
        <button class="btn btn-primary" :class="{ 'is-loading': submitting }"
                :disabled="submitting" @click="start">
          <span v-if="submitting" class="btn-spinner"></span>{{ submitting ? '预测中…' : '发起预测' }}
        </button>
      </div>
      <p v-if="error" class="err-text">{{ error }}</p>
    </div>

    <div class="card" v-if="taskId">
      <div class="card-title"><span class="title-bar"></span>任务执行监控</div>
      <TaskMonitor :task-id="taskId" @done="loadResult" />
    </div>

    <div class="card" v-if="result">
      <div class="card-title"><span class="title-bar"></span>风险预测结果（详细说明描述版）</div>
      <div class="risk-level-row">
        <span class="aux-text">综合风险等级</span>
        <span class="tag risk-level" :class="levelClass(result.risk_level)">
          {{ result.risk_level || 'medium' }}
        </span>
      </div>

      <div class="sub-title">风险条目</div>
      <div class="risk-list">
        <div v-for="(r, i) in (result.risks || [])" :key="i" class="risk-card" :class="levelClass(r.level)">
          <div class="risk-head">
            <span class="tag" :class="levelClass(r.level)">{{ r.level || 'medium' }}</span>
            <span class="risk-title">{{ r.title }}</span>
            <span v-if="r.evidence_id" class="tag" :class="r.pending ? 'tag-warn' : 'tag-ok'">
              {{ r.pending ? '⚠️ 证据待确认' : '✅ 证据核验通过' }}
            </span>
          </div>
          <div v-if="r.description" class="risk-desc">{{ r.description }}</div>
          <div class="risk-detail">
            <p><span class="dk">成因分析：</span>{{ detailOf(r).cause }}</p>
            <p><span class="dk">影响面：</span>{{ detailOf(r).impact }}</p>
            <p><span class="dk">触发条件：</span>{{ detailOf(r).trigger }}</p>
            <p><span class="dk">缓解建议：</span>{{ detailOf(r).mitigation }}</p>
          </div>
        </div>
      </div>

      <div class="sub-title">证据引用</div>
      <EvidenceList :evidence-refs="result.evidence_refs || []" :task-id="taskId" />
    </div>

    <div class="card" v-if="!taskId && !result">
      <EmptyState icon="⚠️" title="结果展示区" desc="选择项目并提交后，将在此展示综合风险等级、风险详细说明与证据引用" />
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import api from '../api'
import TaskMonitor from '../components/TaskMonitor.vue'
import EvidenceList from '../components/EvidenceList.vue'
import KnowledgeTagSelect from '../components/KnowledgeTagSelect.vue'
import EmptyState from '../components/EmptyState.vue'
import GenerationSourceBadge from '../components/GenerationSourceBadge.vue'
import { SOURCE_FALLBACK } from '../config/capabilities'
import { useToast } from '../composables/useToast'
import { setBreadcrumb } from '../composables/useBreadcrumb'
import { expandRiskDetail } from '../utils/aiGenerators'

const STATUS_LABEL = {
  queued: '排队中', running: '运行中', succeeded: '已完成',
  partial_success: '部分成功', failed: '失败', cancelled: '已取消',
}
const toast = useToast()
const projects = ref([])
const tasks = ref([])
const projectId = ref('')
const goal = ref('')
const refTags = ref([])
const submitting = ref(false)
const error = ref('')
const taskId = ref('')
const result = ref(null)

function levelClass(level) {
  return { high: 'tag-danger', medium: 'tag-warn', low: 'tag-ok' }[level] || 'tag-muted'
}
function detailOf(r) { return expandRiskDetail(r) }
function projStatus(pid) {
  const t = tasks.value.find(x => x.project_id === pid)
  return t ? (STATUS_LABEL[t.status] || t.status) : ''
}

onMounted(async () => {
  setBreadcrumb([{ label: '首页', to: '/' }, { label: '项目风险预测' }])
  try {
    const [ps, ts] = await Promise.all([api.listProjects(), api.listTasks().catch(() => [])])
    projects.value = ps
    tasks.value = ts
    if (projects.value.length) projectId.value = projects.value[0].id
  } catch { /* 忽略 */ }
})

async function start() {
  if (submitting.value) return
  error.value = ''
  if (!projectId.value) { error.value = '请选择项目'; toast.warning('请选择项目'); return }
  submitting.value = true
  try {
    const t = await api.createRiskPredict(projectId.value, composeGoal())
    taskId.value = t.id
    toast.success('任务已发起，正在预测风险…')
  } catch (e) {
    error.value = e.response?.data?.detail || String(e)
  } finally {
    submitting.value = false
  }
}

async function loadResult() {
  try { result.value = await api.getRisk(taskId.value) } catch { /* 未完成 */ }
}

function composeGoal() {
  const g = goal.value.trim()
  const tagPart = refTags.value.length ? `参考知识库标签：${refTags.value.join('、')}` : ''
  return [g, tagPart].filter(Boolean).join('；')
}
</script>

<style scoped>
.p1-page { display: flex; flex-direction: column; gap: var(--section-gap); }
.p1-header { display: flex; flex-direction: column; gap: 6px; }
.form-grid { display: flex; align-items: flex-end; gap: var(--inner-gap); flex-wrap: wrap; }
.field { display: flex; flex-direction: column; gap: 6px; min-width: 180px; }
.field.grow { flex: 1; }
.sub-title { font-size: 16px; font-weight: 500; color: var(--text-primary); margin: 18px 0 10px; }
.risk-level-row { display: flex; align-items: center; gap: 10px; }
.risk-level { font-size: 13px; padding: 4px 12px; }
.risk-list { display: flex; flex-direction: column; gap: 10px; }
.risk-card { border: 1px solid var(--border); border-radius: var(--radius-sm); padding: 12px 14px; background: var(--card-bg); }
.risk-card.tag-danger { border-color: var(--danger); }
.risk-card.tag-warn { border-color: var(--warn); }
.risk-card.tag-ok { border-color: var(--ok); }
.risk-head { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.risk-title { font-size: 14px; font-weight: 600; color: var(--text-primary); }
.risk-desc { font-size: 13px; color: var(--text-primary); margin-top: 8px; line-height: 1.6; }
.risk-detail { margin-top: 8px; padding-top: 8px; border-top: 1px dashed var(--border); }
.risk-detail p { font-size: 12.5px; color: var(--text-secondary); line-height: 1.7; margin: 4px 0; }
.risk-detail .dk { font-weight: 600; color: var(--text-primary); }
.err-text { color: var(--danger-strong); margin-top: 10px; font-size: 13px; }
</style>