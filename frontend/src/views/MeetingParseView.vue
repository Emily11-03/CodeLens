<!-- 会议纪要解析（P1 真实业务页）
  上传会议纪要文档（.docx / .pptx / 文本）→ 拆解业务需求、待办、风险、证据，并补充概要/详细设计与测试需求。
  后端接口保持不变；设计/测试段落由前端规则引擎基于会议条目补充生成（仅供参考，见未来规划）。
-->
<template>
  <div class="p1-page">
    <GenerationSourceBadge :source="result && result._source ? result._source : SOURCE_FALLBACK" />
    <div class="p1-header">
      <h1 class="page-title">会议纪要解析</h1>
      <p class="text-sub">上传会议纪要文档，自动拆解业务需求（已确认 / 待完善）、风险、设计方案、测试需求与证据引用。</p>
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
          <label class="aux-text">解析目标（可选）</label>
          <input v-model="goal" placeholder="例如：拆解权限模块需求并识别风险" />
        </div>
        <KnowledgeTagSelect v-model="refTags" />
        <div class="field field-full">
          <label class="aux-text">上传会议纪要（可选）</label>
          <label
            class="dropzone"
            :class="{ 'dz-active': dragging }"
            @dragover.prevent="dragging = true"
            @dragleave.prevent="dragging = false"
            @drop.prevent="onDrop"
          >
            <input type="file" :accept="acceptTypes" style="display:none" @change="onFile" />
            <div class="dz-icon">⬆</div>
            <div class="dz-text">{{ file ? file.name : '点击选择或拖拽文件（.docx / .pptx / 文本）' }}</div>
          </label>
        </div>
        <div class="field-full form-action">
          <button class="btn btn-primary" :class="{ 'is-loading': submitting }"
                  :disabled="submitting" @click="start">
            <span v-if="submitting" class="btn-spinner"></span>{{ submitting ? '解析中…' : '发起解析' }}
          </button>
          <p v-if="error" class="err-text">{{ error }}</p>
        </div>
      </div>
    </div>

    <div class="card" v-if="taskId">
      <div class="card-title"><span class="title-bar"></span>任务执行监控</div>
      <TaskMonitor :task-id="taskId" @done="loadResult" />
    </div>

    <div class="card" v-if="result">
      <div class="card-title"><span class="title-bar"></span>解析结果</div>
      <div class="tab-bar">
        <button v-for="tb in tabs" :key="tb.key" class="tab-btn" :class="{ on: activeTab === tb.key }" @click="activeTab = tb.key">{{ tb.label }}</button>
      </div>

      <!-- 需求 -->
      <div v-show="activeTab === 'req'">
        <div class="sub-title">业务需求 · 已确认项</div>
        <div class="item-list">
          <div v-for="r in reqGroups.confirmed" :key="'c'+r.no" class="item">
            <span>{{ r.text }}</span>
            <span v-if="r.status" class="tag tag-info">{{ r.status }}</span>
            <span v-if="r.evidence_id" class="tag tag-ok">✅ 已核验</span>
          </div>
          <div v-if="!reqGroups.confirmed.length" class="item-empty">暂无明确确认的需求项</div>
        </div>
        <div class="sub-title">业务需求 · 待完善项</div>
        <div class="item-list">
          <div v-for="r in reqGroups.pending" :key="'p'+r.no" class="item">
            <span>{{ r.text }}</span>
            <span class="tag tag-warn">待完善</span>
            <span v-if="r.evidence_id" class="tag tag-warn">⚠️ 证据待确认</span>
          </div>
          <div v-if="!reqGroups.pending.length" class="item-empty">暂无待完善需求项</div>
        </div>
      </div>

      <!-- 风险与待办 -->
      <div v-show="activeTab === 'risk'">
        <div class="sub-title">待办清单</div>
        <div class="item-list">
          <div v-for="(t, i) in (result.todos || [])" :key="'t'+i" class="item">
            <span>{{ t.item }}</span>
            <span v-if="t.owner" class="tag tag-muted">负责人：{{ t.owner }}</span>
          </div>
          <div v-if="!(result.todos || []).length" class="item-empty">暂无待办</div>
        </div>
        <div class="sub-title">风险提示（详细）</div>
        <div class="item-list">
          <div v-for="(k, i) in (result.risks || [])" :key="'k'+i" class="item">
            <span>{{ k.item }}</span>
            <span class="tag" :class="levelClass(k.level)">{{ k.level || 'medium' }}</span>
            <span v-if="k.evidence_id" class="tag" :class="k.pending ? 'tag-warn' : 'tag-ok'">
              {{ k.pending ? '⚠️ 待确认' : '✅ 已核验' }}
            </span>
          </div>
          <div v-if="!(result.risks || []).length" class="item-empty">暂无风险项</div>
        </div>
      </div>

      <!-- 设计方案 -->
      <div v-show="activeTab === 'design'">
        <div class="sub-title">概要设计 / 详细设计方案
          <span class="tag tag-muted">前端规则补充 · 仅供参考</span>
        </div>
        <RichDoc :model-value="designMd" file-base="会议纪要-设计方案" ext="md" :rows="10" />
      </div>

      <!-- 测试需求 -->
      <div v-show="activeTab === 'test'">
        <div class="sub-title">详细测试需求（含环境）
          <span class="tag tag-muted">前端规则补充 · 仅供参考</span>
        </div>
        <RichDoc :model-value="testMd" file-base="会议纪要-测试需求" ext="md" :rows="10" />
      </div>

      <!-- 证据 -->
      <div v-show="activeTab === 'evidence'">
        <div class="sub-title">证据引用</div>
        <EvidenceList :evidence-refs="result.evidence_refs || []" :task-id="taskId" />
      </div>
    </div>

    <div class="card" v-if="!taskId && !result">
      <EmptyState icon="📋" title="结果展示区" desc="选择项目并提交后，将在此展示业务需求、风险、设计方案、测试需求与证据引用" />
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
import { useToast } from '../composables/useToast'
import { setBreadcrumb } from '../composables/useBreadcrumb'
import { groupMeetingRequirements, generateMeetingDesign, generateMeetingTest } from '../utils/aiGenerators'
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
const file = ref(null)
const uploadedText = ref('')
const dragging = ref(false)
const submitting = ref(false)
const error = ref('')
const taskId = ref('')
const result = ref(null)
// V-07：结果分 Tab，降低单页认知负担
const tabs = [
  { key: 'req', label: '业务需求' },
  { key: 'risk', label: '风险与待办' },
  { key: 'design', label: '设计方案' },
  { key: 'test', label: '测试需求' },
  { key: 'evidence', label: '证据引用' },
]
const activeTab = ref('req')

const reqGroups = computed(() => groupMeetingRequirements(result.value?.requirements || []))
const designMd = computed(() => (result.value ? generateMeetingDesign(result.value) : ''))
const testMd = computed(() => (result.value ? generateMeetingTest(result.value) : ''))

function levelClass(level) {
  return { high: 'tag-danger', medium: 'tag-warn', low: 'tag-ok' }[level] || 'tag-muted'
}
function projStatus(pid) {
  const t = tasks.value.find(x => x.project_id === pid)
  return t ? (STATUS_LABEL[t.status] || t.status) : ''
}

onMounted(async () => {
  setBreadcrumb([{ label: '首页', to: '/' }, { label: '会议纪要解析' }])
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
    if (!text || !text.trim()) { toast.warning('未提取到可识别文本，请更换文件'); return }
    file.value = f
    uploadedText.value = text
    toast.success('已读取会议纪要：' + f.name)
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
    const t = await api.createMeetingParse(projectId.value, composeGoal(), file.value)
    taskId.value = t.id
    toast.success('任务已发起，正在解析纪要…')
  } catch (e) {
    error.value = e.response?.data?.detail || String(e)
  } finally {
    submitting.value = false
  }
}

async function loadResult() {
  try { result.value = await api.getMeeting(taskId.value) } catch { /* 未完成 */ }
}

function composeGoal() {
  const g = goal.value.trim()
  const tagPart = refTags.value.length ? `参考知识库标签：${refTags.value.join('、')}` : ''
  const docPart = uploadedText.value ? `会议纪要内容：${uploadedText.value.slice(0, 4000)}` : ''
  return [g, tagPart, docPart].filter(Boolean).join('；')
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
.item-list { display: flex; flex-direction: column; gap: 8px; }
.item { display: flex; align-items: center; gap: 10px; flex-wrap: wrap;
  padding: 10px 12px; border: 1px solid var(--border); border-radius: var(--radius-sm); font-size: 13.5px; }
.item-empty { font-size: 13px; color: var(--text-secondary); padding: 8px 12px; }
.err-text { color: var(--danger-strong); font-size: 13px; }
.tab-bar { display: flex; gap: 4px; margin: 4px 0 8px; border-bottom: 1px solid var(--border); flex-wrap: wrap; }
.tab-btn { background: none; border: none; cursor: pointer; padding: 8px 16px; font-size: 14px; color: var(--text-secondary); border-bottom: 2px solid transparent; }
.tab-btn.on { color: var(--primary); border-bottom-color: var(--primary); font-weight: 600; }
</style>