<!-- 模块3（学生专属）：报告检阅模块
  粘贴/上传论文/实验报告（.docx/.pptx/.txt/.md 等）→ 逐条输出风险清单（位置 / 问题描述 / 改进建议）
  展示：结构化富文本（层次化）/ 源码编辑（次级），可复制/下载。不修改原文、不生成改写全文。
  后端零改动，前端规则引擎生成。
-->
<template>
  <div class="p1-page">
    <GenerationSourceBadge source="local-rule" />
    <div class="p1-header">
      <h1 class="page-title">报告检阅模块</h1>
      <p class="text-sub">导入 Word / PPT 报告或粘贴文本，对学生论文 / 实验报告逐条输出风险清单（位置 · 问题描述 · 改进建议），仅提修改方向，不直接改写原文。</p>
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
          <label class="aux-text">报告 / 论文文本</label>
          <textarea v-model="sourceText" rows="6" placeholder="粘贴论文或实验报告正文，例如：摘要……实验方法……结果……结论……"></textarea>
        </div>
        <div class="field field-full">
          <label class="aux-text">上传报告文件（可选）</label>
          <label
            class="dropzone"
            :class="{ 'dz-active': dragging }"
            @dragover.prevent="dragging = true"
            @dragleave.prevent="dragging = false"
            @drop.prevent="onDrop"
          >
            <input type="file" :accept="acceptTypes" style="display:none" @change="onFile" />
            <div class="dz-icon">⬆</div>
            <div class="dz-text">点击选择或拖拽报告文件（.docx / .pptx / .txt / .md 等）</div>
          </label>
        </div>
        <div class="field-full form-action">
          <button class="btn btn-primary" :class="{ 'is-loading': reviewing }" :disabled="reviewing" @click="review">
            <span v-if="reviewing" class="btn-spinner"></span>{{ reviewing ? '检阅中…' : '开始检阅' }}
          </button>
          <button v-if="sourceText" class="btn btn-secondary" @click="reset">清空</button>
          <p v-if="error" class="err-text">{{ error }}</p>
        </div>
      </div>
    </div>

    <!-- 需要确认审阅侧重点 -->
    <div class="card" v-if="focusList.length">
      <div class="card-title"><span class="title-bar"></span>请确认审阅侧重点</div>
      <p class="text-sub">当前内容可能非报告类或风险判定依据不足，请确认以下信息后再检阅：</p>
      <ul class="hl-list"><li v-for="(q, i) in focusList" :key="i">{{ q }}</li></ul>
    </div>

    <div class="card" v-if="result">
      <div class="card-title"><span class="title-bar"></span>风险清单（结构化预览 / 可编辑 / 下载）</div>
      <RichDoc v-model="result" storage-key="codelens_draft_report_review" file-base="实验报告审阅结果" ext="md" :rows="14" />
    </div>

    <div class="card" v-if="!result && !focusList.length">
      <EmptyState icon="🔍" title="风险清单展示区" desc="提交报告后，将在此逐条输出风险清单（位置 / 问题 / 建议），可切换源码编辑、复制、下载" />
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import api from '../api'
import KnowledgeTagSelect from '../components/KnowledgeTagSelect.vue'
import EmptyState from '../components/EmptyState.vue'
import GenerationSourceBadge from '../components/GenerationSourceBadge.vue'
import RichDoc from '../components/RichDoc.vue'
import { useToast } from '../composables/useToast'
import { setBreadcrumb } from '../composables/useBreadcrumb'
import { detectReportReview, buildReviewFocusQuestions, generateReportReview } from '../utils/aiGenerators'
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
const refTags = ref([])
const sourceText = ref('')
const dragging = ref(false)
const reviewing = ref(false)
const error = ref('')
const result = ref('')
const focusList = ref([])

function projStatus(pid) {
  const t = tasks.value.find(x => x.project_id === pid)
  return t ? (STATUS_LABEL[t.status] || t.status) : ''
}

onMounted(async () => {
  setBreadcrumb([{ label: '首页', to: '/' }, { label: '报告检阅模块' }])
  try {
    const [ps, ts] = await Promise.all([api.listProjects(), api.listTasks().catch(() => [])])
    projects.value = ps
    tasks.value = ts
  } catch { /* 忽略 */ }
})

function onFile(e) { const f = e.target.files[0]; if (f) readFile(f) }
function onDrop(e) { dragging.value = false; const f = e.dataTransfer.files[0]; if (f) readFile(f) }
async function readFile(f) {
  try {
    const text = await extractFileText(f)
    if (!text || !text.trim()) {
      toast.warning('未提取到可识别文本，请上传含文字的报告或改用粘贴文本')
      return
    }
    sourceText.value = (sourceText.value ? sourceText.value + '\n' : '') + text
    toast.success('已读取报告文件：' + f.name)
  } catch (e) {
    toast.error(e.message || '文件解析失败，请改用粘贴文本')
  }
}

function reset() { sourceText.value = ''; result.value = ''; focusList.value = []; error.value = '' }

function review() {
  error.value = ''
  focusList.value = []
  const check = detectReportReview(sourceText.value)
  if (!check.ok) {
    if (check.needFocus) {
      focusList.value = buildReviewFocusQuestions()
      toast.info(check.message)
    } else {
      error.value = check.message
      toast.warning(check.message)
    }
    return
  }
  reviewing.value = true
  setTimeout(() => {
    result.value = generateReportReview(sourceText.value)
    reviewing.value = false
    toast.success('风险清单已生成（未改写原文）')
  }, 200)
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
.hl-list { padding-left: 20px; color: var(--text-primary); font-size: 13.5px; line-height: 1.9; }
.err-text { color: var(--danger-strong); font-size: 13px; }
</style>