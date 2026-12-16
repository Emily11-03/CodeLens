<!-- 模块2（学生专属）：课件辅助模块
  粘贴/上传课件（.docx/.pptx/.txt/.md 等）→ 选择【纯文字笔记版】/【文档结构版】→ 生成知识框架笔记
  展示：结构化富文本（层次化）/ 源码编辑（次级），可复制/下载。
  职责边界：仅生成知识点框架笔记，不改写课件原文、不生成习题。后端零改动，前端规则引擎生成。
-->
<template>
  <div class="p1-page">
    <GenerationSourceBadge source="local-rule" />
    <div class="p1-header">
      <h1 class="page-title">课件辅助模块</h1>
      <p class="text-sub">导入 Word / PPT 课件或粘贴文本，提取关键字并梳理知识点，生成层级清晰的知识框架笔记（纯文字版 / 文档结构版）。</p>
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
          <label class="aux-text">课件文本</label>
          <textarea v-model="sourceText" rows="6" placeholder="粘贴课件内容，例如：软件工程第一章 需求分析……"></textarea>
        </div>
        <div class="field field-full">
          <label class="aux-text">上传课件文件（可选）</label>
          <label
            class="dropzone"
            :class="{ 'dz-active': dragging }"
            @dragover.prevent="dragging = true"
            @dragleave.prevent="dragging = false"
            @drop.prevent="onDrop"
          >
            <input type="file" :accept="acceptTypes" style="display:none" @change="onFile" />
            <div class="dz-icon">⬆</div>
            <div class="dz-text">点击选择或拖拽课件文件（.docx / .pptx / .txt / .md 等）</div>
          </label>
        </div>
        <div class="field field-full">
          <label class="aux-text">输出形式（单选）</label>
          <div class="radio-row">
            <label class="radio-item" :class="{ on: mode === 'text' }">
              <input type="radio" value="text" v-model="mode" /> 纯文字笔记版（段落式、条理化，适合阅读背诵）
            </label>
            <label class="radio-item" :class="{ on: mode === 'structure' }">
              <input type="radio" value="structure" v-model="mode" /> 文档结构版（一/二/三级知识点 + 要点清单，适合复习大纲）
            </label>
          </div>
        </div>
        <div class="field-full form-action">
          <button class="btn btn-primary" :class="{ 'is-loading': generating }" :disabled="generating" @click="generate">
            <span v-if="generating" class="btn-spinner"></span>{{ generating ? '生成中…' : '生成知识框架' }}
          </button>
          <button v-if="sourceText" class="btn btn-secondary" @click="reset">清空</button>
          <p v-if="error" class="err-text">{{ error }}</p>
        </div>
      </div>
    </div>

    <div class="card" v-if="result">
      <div class="card-title"><span class="title-bar"></span>知识框架笔记（结构化预览 / 可编辑 / 下载）</div>
      <RichDoc v-model="result" storage-key="codelens_draft_courseware" file-base="课件知识点笔记" ext="md" :rows="14" />
    </div>

    <div class="card" v-if="!result">
      <EmptyState icon="🎞️" title="课件笔记展示区" desc="选择输出形式并提交后，将在此生成结构化知识框架笔记，可切换源码编辑、复制、下载" />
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
import { detectCoursewareInsufficient, generateCourseware } from '../utils/aiGenerators'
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
const mode = ref('text')
const dragging = ref(false)
const generating = ref(false)
const error = ref('')
const result = ref('')

function projStatus(pid) {
  const t = tasks.value.find(x => x.project_id === pid)
  return t ? (STATUS_LABEL[t.status] || t.status) : ''
}

onMounted(async () => {
  setBreadcrumb([{ label: '首页', to: '/' }, { label: '课件辅助模块' }])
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
      toast.warning('未提取到可识别文本，请上传含文字的课件或改用粘贴文本')
      return
    }
    sourceText.value = (sourceText.value ? sourceText.value + '\n' : '') + text
    toast.success('已读取课件文件：' + f.name)
  } catch (e) {
    toast.error(e.message || '文件解析失败，请改用粘贴文本')
  }
}

function reset() { sourceText.value = ''; result.value = ''; error.value = '' }

function generate() {
  error.value = ''
  const check = detectCoursewareInsufficient(sourceText.value)
  if (!check.ok) {
    error.value = check.message
    toast.warning(check.message)
    return
  }
  generating.value = true
  setTimeout(() => {
    result.value = generateCourseware(sourceText.value, mode.value)
    generating.value = false
    toast.success('知识框架笔记已生成')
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
.radio-row { display: flex; gap: 12px; flex-wrap: wrap; }
.radio-item {
  display: flex; align-items: center; gap: 8px;
  border: 1px solid var(--border); border-radius: var(--radius-sm);
  padding: 10px 14px; cursor: pointer; font-size: 13px; color: var(--text-primary);
  transition: all 0.18s ease; background: var(--card-bg);
}
.radio-item:hover { border-color: var(--primary-light); }
.radio-item.on { border-color: var(--primary); background: var(--primary-soft); color: var(--primary); font-weight: 600; }
.radio-item input { width: auto; }
.err-text { color: var(--danger-strong); font-size: 13px; }
</style>