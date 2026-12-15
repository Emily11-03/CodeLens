<template>
  <div>
    <!-- 项目信息区 -->
    <div class="card">
      <div class="card-title"><span class="title-bar"></span>项目信息</div>
      <div class="info-row">
        <span class="text-sub">项目 ID</span>
        <code class="id-code">{{ projectId }}</code>
        <button class="btn btn-ghost btn-sm" @click="$router.push(`/projects/${projectId}`)">
          ← 项目详情
        </button>
      </div>
    </div>

    <!-- 文件上传区（拖拽上传卡片样式） -->
    <div class="card">
      <div class="card-title"><span class="title-bar"></span>上传项目文件</div>
      <label class="dropzone" :class="{ 'dz-active': dragging }"
             @dragover.prevent="dragging = true"
             @dragleave.prevent="dragging = false"
             @drop.prevent="onDrop">
        <input type="file" multiple @change="onFiles" style="display:none" ref="fileInput" />
        <div class="dz-icon"><AppIcon name="upload" :size="28" /></div>
        <div class="dz-text">点击或拖拽文件到此处上传</div>
        <div class="text-faint dz-hint">{{ uploadHint }}</div>
      </label>
      <div v-if="files.length" class="file-list">
        <div v-for="(f, i) in files" :key="i" class="file-item">
          <span class="file-name"><AppIcon name="file-text" :size="14" /> {{ f.name }}</span>
          <span class="text-faint">{{ (f.size / 1024).toFixed(1) }} KB</span>
        </div>
      </div>
      <div v-if="uploadResult" class="upload-result">
        <span class="tag tag-ok">已保存 {{ uploadResult.saved?.length || 0 }}</span>
        <span v-if="uploadResult.extracted_files != null" class="tag tag-ok">已解压 {{ uploadResult.extracted_files }} 个文件</span>
        <span v-if="uploadResult.extracted_docs?.length" class="tag tag-ok">已抽取正文 {{ uploadResult.extracted_docs.length }} 篇</span>
        <span v-if="uploadResult.skipped_binary?.length" class="tag tag-warn">
          已过滤 {{ uploadResult.skipped_binary.length }}
        </span>
      </div>
    </div>

    <!-- 分析目标输入（身份化占位 + 内置/自定义模板） -->
    <div class="card">
      <div class="card-title"><span class="title-bar"></span>分析目标</div>

      <div class="template-row" v-if="(identityConfig.templates || []).length || customTemplates.length">
        <label class="text-sub">任务模板</label>
        <select v-model="selectedTemplate" class="select-input" @change="applyTemplate">
          <option value="">— 选择模板快速填充 —</option>
          <optgroup label="内置模板">
            <option v-for="t in (identityConfig.templates || [])" :key="t" :value="'builtin:' + t">{{ t }}</option>
          </optgroup>
          <optgroup v-if="customTemplates.length" label="我的模板">
            <option v-for="t in customTemplates" :key="t.id" :value="'custom:' + t.id">{{ t.goal }}</option>
          </optgroup>
        </select>
      </div>

      <textarea v-model="goal" rows="3" :placeholder="identityConfig.goalPlaceholder || '请输入分析目标'" style="margin-top:12px"></textarea>

      <div class="template-actions">
        <button class="btn btn-secondary btn-sm" :disabled="!goal.trim()" @click="saveTemplate">另存为模板</button>
        <span class="text-faint">保存后可在「我的模板」中快速复用</span>
      </div>

      <div v-if="customTemplates.length" class="my-templates">
        <span class="text-sub">我的模板：</span>
        <span v-for="t in customTemplates" :key="t.id" class="my-tpl">
          <template v-if="editingId === t.id">
            <input v-model="editGoal" class="tpl-edit-input" @keyup.enter="saveEdit(t.id)" />
            <button class="tpl-btn" title="保存" @click="saveEdit(t.id)">✓</button>
            <button class="tpl-btn" title="取消" @click="cancelEdit">✕</button>
          </template>
          <template v-else>
            <span v-tooltip="t.goal" class="tpl-text">{{ t.goal }}</span>
            <button class="tpl-btn" title="编辑模板" @click="startEdit(t)">✎</button>
            <button class="tpl-del" title="删除模板" @click="removeTpl(t.id)">×</button>
          </template>
        </span>
      </div>
    </div>

    <!-- 提交 -->
    <div class="card submit-card">
      <button
        class="btn btn-primary"
        :class="{ 'is-loading': submitting }"
        :disabled="submitting"
        @click="submit"
      >
        <span v-if="submitting" class="btn-spinner"></span>
        {{ submitting ? '提交中…' : '提交任务 →' }}
      </button>
      <p v-if="error" class="err-text">{{ error }}</p>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import api from '../api'
import AppIcon from '../components/AppIcon.vue'
import { CAPABILITY, REJECTED_EXTS, MAX_UPLOAD_BYTES } from '../config/capabilities'
import { currentIdentity } from '../composables/useIdentity'
import { getIdentityConfig } from '../composables/useIdentityConfig'
import { useToast } from '../composables/useToast'
import { setBreadcrumb } from '../composables/useBreadcrumb'
import { customTemplates, addTemplate, removeTemplate, updateTemplate } from '../composables/useTemplates'

const route = useRoute()
const router = useRouter()
const toast = useToast()
const projectId = route.params.projectId
const files = ref([])
const uploadResult = ref(null)
const goal = ref('')
const error = ref('')
const dragging = ref(false)
const fileInput = ref(null)
const selectedTemplate = ref('')
const submitting = ref(false)
const editingId = ref('')
const editGoal = ref('')

// 拖拽/选择文件合法性（与后端 BINARY_EXTS、50MB 限制对齐；.docx/.pdf 由后端抽取正文，放行）
const uploadHint = CAPABILITY.upload.hint

function isBadFile(f) {
  const ext = '.' + String(f.name || '').split('.').pop().toLowerCase()
  return REJECTED_EXTS.includes(ext) || f.size > MAX_UPLOAD_BYTES
}

const identityConfig = computed(() => getIdentityConfig(currentIdentity.value?.key))

onMounted(() => {
  setBreadcrumb([
    { label: '首页', to: '/' },
    { label: '项目详情', to: `/projects/${projectId}` },
    { label: '新建任务' },
  ])
  // vue-router 已对 query 解码一次，直接使用，避免含 % 的目标文本二次解码抛 URIError（P2-4）
  if (route.query.goal) goal.value = String(route.query.goal)
})

function applyTemplate() {
  const v = selectedTemplate.value
  if (!v) return
  if (v.startsWith('custom:')) {
    const id = v.slice('custom:'.length)
    const t = customTemplates.find(x => x.id === id)
    if (t) goal.value = t.goal
  } else if (v.startsWith('builtin:')) {
    goal.value = v.slice('builtin:'.length)
  }
}

function saveTemplate() {
  const g = goal.value.trim()
  if (!g) { toast.warning('请先填写分析目标'); return }
  const t = addTemplate(g)
  if (!t) { toast.info('该模板已存在'); return }
  toast.success('已保存到我的模板')
}

function removeTpl(id) {
  removeTemplate(id)
  toast.success('模板已删除')
}

function startEdit(t) {
  editingId.value = t.id
  editGoal.value = t.goal
}

function saveEdit(id) {
  if (!editGoal.value.trim()) { toast.warning('模板内容不能为空'); return }
  updateTemplate(id, editGoal.value)
  editingId.value = ''
  editGoal.value = ''
  toast.success('模板已更新')
}

function cancelEdit() {
  editingId.value = ''
  editGoal.value = ''
}

function onFiles(e) {
  const all = Array.from(e.target.files)
  const bad = all.filter(isBadFile)
  files.value = all.filter(f => !isBadFile(f))
  if (bad.length) toast.warning(`已忽略 ${bad.length} 个非法/超大文件：${bad.slice(0, 3).map(f => f.name).join('、')}${bad.length > 3 ? '…' : ''}`)
}

function onDrop(e) {
  const all = Array.from(e.dataTransfer.files)
  const bad = all.filter(isBadFile)
  files.value = all.filter(f => !isBadFile(f))
  dragging.value = false
  if (bad.length) toast.warning(`已忽略 ${bad.length} 个非法/超大文件：${bad.slice(0, 3).map(f => f.name).join('、')}${bad.length > 3 ? '…' : ''}`)
}

async function submit() {
  if (submitting.value) return
  error.value = ''
  if (!goal.value.trim()) {
    error.value = '请填写分析目标后再提交'
    toast.warning('请填写分析目标后再提交')
    return
  }
  submitting.value = true
  try {
    // P2-1：对所有 .zip 逐个解压；其余文件常规上传。
    // P1-06：.docx/.pdf 由后端抽取正文为 .extracted.txt 后进入审查链路。
    const zips = files.value.filter((f) => /\.zip$/i.test(f.name))
    const rest = files.value.filter((f) => !/\.zip$/i.test(f.name))
    let extractedFiles = null
    const zipExtractedDocs = []
    if (zips.length) {
      extractedFiles = 0
      for (const z of zips) {
        const r = await api.uploadZip(projectId, z)
        extractedFiles += r.extracted_files || 0
        if (Array.isArray(r.extracted_docs)) zipExtractedDocs.push(...r.extracted_docs)
      }
    }
    let fileResult = { saved: [], skipped_binary: [], extracted_docs: [] }
    if (rest.length > 0) {
      const form = new FormData()
      rest.forEach((f) => form.append('files', f))
      fileResult = await api.uploadFiles(projectId, form)
    }
    uploadResult.value = {
      ...fileResult,
      extracted_files: extractedFiles,
      // P1-01：压缩包内被抽取正文的文档同样计入「已抽取正文」统计
      extracted_docs: [...(fileResult.extracted_docs || []), ...zipExtractedDocs],
    }
    const task = await api.createTask(projectId, goal.value)
    toast.success('任务已创建，正在跳转…')
    router.push(`/tasks/${task.id}/run`)
  } catch (e) {
    error.value = e.response?.data?.detail || String(e)
  } finally {
    submitting.value = false
  }
}
</script>

<style scoped>
.info-row { display: flex; align-items: center; gap: 12px; }
.id-code {
  font-family: ui-monospace, Consolas, monospace;
  font-size: 12px;
  background: var(--border-soft);
  padding: 3px 8px;
  border-radius: 6px;
  color: var(--text-sub);
}
.dropzone {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  border: 2px dashed var(--border);
  border-radius: var(--radius);
  padding: 28px;
  cursor: pointer;
  transition: border-color 0.15s, background 0.15s;
  text-align: center;
}
.dropzone:hover, .dz-active { border-color: var(--primary); background: var(--primary-soft); }
.dz-icon { color: var(--primary); display: flex; justify-content: center; }
.dz-text { margin-top: 8px; font-size: 14px; font-weight: 500; color: var(--text); }
.dz-hint { margin-top: 6px; }
.file-list { margin-top: 14px; }
.file-name { display: inline-flex; align-items: center; gap: 6px; }
.file-item {
  display: flex;
  justify-content: space-between;
  padding: 8px 12px;
  background: var(--border-soft);
  border-radius: var(--radius-sm);
  margin-bottom: 6px;
  font-size: 13px;
}
.upload-result { margin-top: 12px; display: flex; gap: 8px; }
.template-row { margin-bottom: 4px; }
.select-input {
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 9px 12px;
  width: 100%;
  font-size: 13.5px;
  background: var(--card);
  margin-top: 6px;
  cursor: pointer;
}
.template-actions { display: flex; align-items: center; gap: 10px; margin-top: 10px; }
.my-templates { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin-top: 12px; }
.my-tpl {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  background: var(--border-soft);
  border-radius: 12px;
  padding: 3px 6px 3px 10px;
  font-size: 12px;
  color: var(--text-secondary);
}
.tpl-del {
  background: none;
  border: none;
  cursor: pointer;
  color: var(--text-faint);
  font-size: 14px;
  line-height: 1;
}
.tpl-del:hover { color: var(--danger); }
.tpl-text { max-width: 160px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.tpl-btn {
  background: none;
  border: none;
  cursor: pointer;
  color: var(--text-secondary);
  font-size: 12px;
  line-height: 1;
}
.tpl-btn:hover { color: var(--primary); }
.tpl-edit-input {
  width: 160px;
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 2px 6px;
  font-size: 12px;
}
.submit-card { text-align: right; }
.err-text { color: var(--danger-strong); margin-top: 10px; font-size: 13px; text-align: left; }
@media (max-width: 600px) {
  .dropzone { padding: 20px 14px; }
}
</style>