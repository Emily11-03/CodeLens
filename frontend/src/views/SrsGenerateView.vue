<!-- 模块2：业务需求提取分析 & SRS 文档生成（在职开发者专属）
  输入业务描述 / 会议纪要文本 / 上传纪要文件（.docx/.pptx/.txt/.md 等）+ 绑定项目 + 参考标签 → 提取结构化 SRS
  校验：模糊/信息不全 → 列出缺失项确认，不脑补；提供【基于这份 SRS 生成设计文档】跳转设计页
  展示：结构化富文本（主）+ 源码编辑（次级）
-->
<template>
  <div class="p1-page">
    <GenerationSourceBadge source="local-rule" />
    <div class="p1-header">
      <h1 class="page-title">业务需求提取分析（SRS 生成）</h1>
      <p class="text-sub">从业务描述 / 会议纪要中提取业务目标、用户角色、功能与非功能需求、约束与风险，生成标准软件需求规格说明书（SRS）。</p>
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
        <div class="field field-full">
          <label class="aux-text">业务描述 / 会议纪要文本</label>
          <textarea v-model="inputText" rows="6" placeholder="粘贴原始业务描述或会议纪要，例如：系统需要支持用户登录，管理员可管理权限，性能要求并发 500..."></textarea>
        </div>
        <div class="field field-full">
          <label class="aux-text">上传纪要文件（可选）</label>
          <label
            class="dropzone"
            :class="{ 'dz-active': dragging }"
            @dragover.prevent="dragging = true"
            @dragleave.prevent="dragging = false"
            @drop.prevent="onDrop"
          >
            <input type="file" :accept="acceptTypes" style="display:none" @change="onFile" />
            <div class="dz-icon">⬆</div>
            <div class="dz-text">点击选择或拖拽纪要文件（.docx / .pptx / .txt / .md 等）</div>
          </label>
        </div>
        <div class="field-full form-action">
          <button class="btn btn-primary" :class="{ 'is-loading': generating }" :disabled="generating" @click="generate">
            <span v-if="generating" class="btn-spinner"></span>{{ generating ? '提取中…' : '提取需求生成 SRS' }}
          </button>
          <button v-if="inputText" class="btn btn-secondary" @click="reset">清空</button>
          <p v-if="error" class="err-text">{{ error }}</p>
        </div>
      </div>
    </div>

    <!-- 缺失项确认（不生成） -->
    <div class="card" v-if="clarifyList.length">
      <div class="card-title"><span class="title-bar"></span>需求信息不完整（暂不生成）</div>
      <p class="text-sub">为不臆造需求，请补充以下缺失信息后再生成 SRS：</p>
      <ul class="hl-list"><li v-for="(m, i) in clarifyList" :key="i">{{ m }}</li></ul>
    </div>

    <!-- SRS 结果 -->
    <div class="card" v-if="srsText">
      <div class="flex-between">
        <div class="card-title"><span class="title-bar"></span>SRS 文档（结构化预览 / 在线编辑）</div>
        <div class="result-actions">
          <button class="btn btn-primary btn-sm" @click="goDesign">🧩 基于这份 SRS 生成设计文档 →</button>
        </div>
      </div>
      <RichDoc v-model="srsText" storage-key="codelens_draft_srs" file-base="软件需求规格说明书SRS" ext="md" :rows="12" />
    </div>

    <div class="card" v-if="!srsText && !clarifyList.length">
      <EmptyState icon="📑" title="SRS 结果展示区" desc="输入业务描述并提取后，将在此展示结构化需求规格说明书，可复制 / 下载 / 跳转生成设计文档" />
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
import RichDoc from '../components/RichDoc.vue'
import { useToast } from '../composables/useToast'
import { setBreadcrumb } from '../composables/useBreadcrumb'
import { analyzeSrsMissing, generateSrs } from '../utils/aiGenerators'
import { extractFileText, SUPPORTED_ACCEPT } from '../utils/fileParser'

const STATUS_LABEL = {
  queued: '排队中', running: '运行中', succeeded: '已完成',
  partial_success: '部分成功', failed: '失败', cancelled: '已取消',
}
const acceptTypes = SUPPORTED_ACCEPT
const router = useRouter()
const toast = useToast()
const projects = ref([])
const tasks = ref([])
const projectId = ref('')
const refTags = ref([])
const inputText = ref('')
const dragging = ref(false)
const generating = ref(false)
const error = ref('')
const srsText = ref('')
const clarifyList = ref([])

const projectName = computed(() => projects.value.find(p => p.id === projectId.value)?.name || '')

function projStatus(pid) {
  const t = tasks.value.find(x => x.project_id === pid)
  return t ? (STATUS_LABEL[t.status] || t.status) : ''
}

onMounted(async () => {
  setBreadcrumb([{ label: '首页', to: '/' }, { label: '业务需求提取分析（SRS 生成）' }])
  try {
    const [ps, ts] = await Promise.all([api.listProjects(), api.listTasks().catch(() => [])])
    projects.value = ps
    tasks.value = ts
  } catch { /* 忽略 */ }
})

function onFile(e) {
  const f = e.target.files[0]
  if (f) readFile(f)
}
function onDrop(e) {
  dragging.value = false
  const f = e.dataTransfer.files[0]
  if (f) readFile(f)
}
async function readFile(f) {
  try {
    const text = await extractFileText(f)
    if (!text || !text.trim()) {
      toast.warning('未提取到可识别文本，请上传含文字的纪要文件或改用粘贴文本')
      return
    }
    inputText.value = (inputText.value ? inputText.value + '\n' : '') + text
    toast.success('已读取纪要文件：' + f.name)
  } catch (e) {
    toast.error(e.message || '文件解析失败，请改用粘贴文本')
  }
}

function reset() {
  inputText.value = ''
  srsText.value = ''
  clarifyList.value = []
  error.value = ''
}

function generate() {
  error.value = ''
  clarifyList.value = []
  const t = inputText.value.trim()
  if (!t) {
    error.value = '请输入业务描述或上传会议纪要'
    toast.warning(error.value)
    return
  }
  const missing = analyzeSrsMissing(t)
  if (missing.length) {
    clarifyList.value = missing
    toast.info('需求信息不完整，请补充后再生成')
    return
  }
  generating.value = true
  setTimeout(() => {
    srsText.value = generateSrs(t, { project: projectName.value, tags: refTags.value })
    generating.value = false
    toast.success('SRS 已生成')
  }, 200)
}

// 携带 SRS 跳转设计生成页
function goDesign() {
  try {
    sessionStorage.setItem('codelens_srs_draft', srsText.value)
    sessionStorage.setItem('codelens_srs_meta', JSON.stringify({
      projectId: projectId.value, project: projectName.value, tags: refTags.value,
    }))
  } catch { /* ignore */ }
  router.push('/design-generate')
}
</script>

<style scoped>
.p1-page { display: flex; flex-direction: column; gap: var(--section-gap); }
.p1-header { display: flex; flex-direction: column; gap: 6px; }
.form-grid { display: flex; align-items: flex-end; gap: var(--inner-gap); flex-wrap: wrap; }
.field { display: flex; flex-direction: column; gap: 6px; min-width: 200px; }
.field-full { width: 100%; }
.form-action { display: flex; align-items: center; gap: 10px; }
.dropzone {
  display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 6px;
  border: 1.5px dashed var(--border); border-radius: var(--radius-sm);
  padding: 18px; cursor: pointer; color: var(--text-secondary);
  background: var(--border-soft); transition: all 0.18s ease;
}
.dropzone:hover, .dropzone.dz-active { border-color: var(--primary); background: var(--primary-soft); color: var(--primary); }
.dz-icon { font-size: 20px; }
.dz-text { font-size: 13px; }
.result-actions { display: flex; gap: 8px; flex-wrap: wrap; }
.err-text { color: var(--danger-strong); font-size: 13px; }
.hl-list { padding-left: 20px; color: var(--text-primary); font-size: 13.5px; line-height: 1.9; }
</style>