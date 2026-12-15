<!-- 私有知识库管理（三卡分区重构）
  ① 检索区：名称 / 标签关键词检索（支持全局搜索跳转 ?q=&doc= 定位）
  ② 导入文档区：网格多列表单（标题·类型·版本·内容·标签·颜色）
  ③ 文档列表区：多选批量删除、批量打标签（服务端持久化，一次请求）、详情弹窗（Markdown 预览）
  说明：批量打标签与批量删除均调用后端批量端点（N-3），返回成功/失败明细。
-->
<template>
  <div class="p1-page">
    <!-- ① 检索区 -->
    <div class="card">
      <div class="card-title"><span class="title-bar"></span>检索文档</div>
      <div class="search-row">
        <input v-model="docKeyword" class="search-input" placeholder="输入名称或标签关键词检索…" />
        <button v-if="docKeyword" class="btn btn-secondary btn-sm" @click="docKeyword = ''">清空</button>
        <span class="search-count">共 {{ docs.length }} 篇 · 命中 {{ filteredDocs.length }} 篇</span>
      </div>
      <div v-if="allTags.length" class="tag-filter">
        <span class="tf-label">标签筛选：</span>
        <button class="tf-chip" :class="{ on: !activeTag }" @click="activeTag = ''">全部</button>
        <button v-for="tg in allTags" :key="tg" class="tf-chip" :class="{ on: activeTag === tg }" @click="activeTag = tg">#{{ tg }}</button>
      </div>
    </div>

    <!-- ② 导入文档区 -->
    <div class="card">
      <div class="card-title"><span class="title-bar"></span>导入知识文档</div>
      <p class="text-sub">导入内部规范文档，作为代码分析辅助证据源（笔记 / 提纲 / 风险预测任务会读取知识库）。</p>
      <div class="import-grid">
        <div class="field">
          <label class="aux-text">标题</label>
          <input v-model="form.title" placeholder="文档标题" />
        </div>
        <div class="field">
          <label class="aux-text">文档类型</label>
          <select v-model="form.doc_type">
            <option value="manual">手动</option>
            <option value="requirement">需求</option>
            <option value="spec">规范标准</option>
          </select>
        </div>
        <div class="field">
          <label class="aux-text">版本（可选）</label>
          <input v-model="form.doc_version" placeholder="v1.0" />
        </div>
        <div class="field">
          <label class="aux-text">标签（逗号分隔）</label>
          <input v-model="form.tags" placeholder="如：安全,规范" />
        </div>
        <div class="field">
          <label class="aux-text">标签颜色</label>
          <div class="color-picker">
            <button
              v-for="c in TAG_COLORS"
              :key="c.key"
              type="button"
              class="color-dot"
              :class="[c.cls, { on: form.tagColor === c.key }]"
              :title="c.label"
              @click="form.tagColor = c.key"
            ></button>
          </div>
        </div>
        <div class="field field-full">
          <label class="aux-text">内容</label>
          <textarea v-model="form.content" rows="5" placeholder="文档内容（支持 Markdown：标题 / 列表 / 代码块 / 加粗）"></textarea>
        </div>
        <div class="field-full import-action">
          <button class="btn btn-primary" :class="{ 'is-loading': submitting }" :disabled="submitting" @click="create">
            <span v-if="submitting" class="btn-spinner"></span>{{ submitting ? '导入中…' : '导入文档' }}
          </button>
          <p v-if="error" class="err-text">{{ error }}</p>
        </div>
      </div>
    </div>

    <!-- ③ 文档列表区 -->
    <div class="card">
      <div class="list-head">
        <div class="card-title"><span class="title-bar"></span>文档列表（{{ docs.length }}）</div>
        <div class="batch-bar">
          <label class="select-all">
            <input type="checkbox" :checked="allSelected" :disabled="!filteredDocs.length" @change="toggleSelectAll" />
            全选
          </label>
          <input v-model="batchTags" class="batch-input" placeholder="批量标签，逗号分隔" />
          <button class="btn btn-secondary btn-sm" :disabled="!selectedIds.length" @click="applyBatchTags">批量打标签</button>
          <button class="btn btn-danger btn-sm" :disabled="!selectedIds.length" @click="batchRemove">批量删除</button>
          <span class="sel-count">已选 {{ selectedIds.length }}</span>
        </div>
      </div>

      <SkeletonBlock v-if="loading" variant="task-list" :count="2" />
      <EmptyState
        v-else-if="filteredDocs.length === 0"
        icon="🔒"
        title="暂无文档"
        :desc="docs.length === 0 ? '在上方导入第一篇知识文档' : '没有匹配的文档，试试其他关键词'"
      />
      <div v-else class="doc-list">
        <div v-for="d in filteredDocs" :key="d.id" :id="'doc-' + d.id" class="doc-row" :class="{ selected: selectedIds.includes(d.id), 'focus-flash': focusDocId === d.id }">
          <input type="checkbox" class="row-check" :checked="selectedIds.includes(d.id)" @change="toggleSelect(d.id)" />
          <div class="doc-main">
            <div class="doc-head">
              <span class="doc-title">{{ d.title }}</span>
              <span class="tag tag-info">{{ d.doc_type || 'manual' }}</span>
              <span v-if="d.doc_version" class="tag tag-muted">{{ d.doc_version }}</span>
              <span v-for="(tg, i) in (d.tags || [])" :key="i" class="tag" :class="tagClass(tg, d.tag_colors)">#{{ tg }}</span>
            </div>
            <div class="doc-meta">来源类型：{{ d.source_type }} · 导入于 {{ formatTime(d.created_at) }}</div>
          </div>
          <div class="doc-actions">
            <button class="btn btn-secondary btn-sm" @click="openDetail(d)">查看详情</button>
            <button class="btn btn-secondary btn-sm" @click="remove(d.id)">删除</button>
          </div>
        </div>
      </div>
    </div>

    <!-- 详情弹窗（Markdown 预览，P1-3：复用可访问 BaseDialog） -->
    <BaseDialog :visible="!!detailDoc" :title="detailDoc ? detailDoc.title : ''" @close="closeDetail">
      <template v-if="detailDoc">
        <div class="ekb-modal-tags">
          <span class="tag tag-info">{{ detailDoc.doc_type || 'manual' }}</span>
          <span v-if="detailDoc.doc_version" class="tag tag-muted">{{ detailDoc.doc_version }}</span>
          <span v-for="(tg, i) in (detailDoc.tags || [])" :key="i" class="tag" :class="tagClass(tg, detailDoc.tag_colors)">#{{ tg }}</span>
        </div>
        <div class="ekb-markdown" v-html="renderMarkdown(detailDoc.content)"></div>
        <template v-if="detailDoc.outline">
          <div class="sub-title">知识提纲</div>
          <div class="ekb-markdown" v-html="renderMarkdown(detailDoc.outline)"></div>
        </template>
      </template>
    </BaseDialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, watch, nextTick } from 'vue'
import { useRoute } from 'vue-router'
import api from '../api'
import EmptyState from '../components/EmptyState.vue'
import SkeletonBlock from '../components/SkeletonBlock.vue'
import BaseDialog from '../components/BaseDialog.vue'
import { useToast } from '../composables/useToast'
import { confirmDialog } from '../composables/useConfirm'
import { setBreadcrumb } from '../composables/useBreadcrumb'
import { setPageTitle } from '../utils/title'
import { TAG_COLORS, tagClass } from '../utils/tagColors'
import { renderMarkdown } from '../utils/markdown'
import { defaultKbTags } from '../composables/usePreferences'

const toast = useToast()
const route = useRoute()
const docs = ref([])
const loading = ref(true)
const submitting = ref(false)
const error = ref('')
// P1-04 / N-1：接收全局搜索跳转参数（q 筛选、doc 定位并打开详情）
const docKeyword = ref(String(route.query.q || ''))
const focusDocId = ref(String(route.query.doc || ''))
let focusDone = false
const selectedIds = ref([])
const batchTags = ref('')
const detailDoc = ref(null)

const form = reactive({
  title: '', content: '', doc_type: 'manual', doc_version: '',
  tags: defaultKbTags.value.join(','), tagColor: 'primary',
})

const activeTag = ref('')
const allTags = computed(() => {
  const set = new Set()
  docs.value.forEach(d => (d.tags || []).forEach(t => set.add(t)))
  return Array.from(set)
})
const filteredDocs = computed(() => {
  const kw = docKeyword.value.trim().toLowerCase()
  return docs.value.filter(d => {
    if (activeTag.value && !(d.tags || []).includes(activeTag.value)) return false
    if (!kw) return true
    const inTitle = String(d.title || '').toLowerCase().includes(kw)
    const inTags = (d.tags || []).some(t => String(t).toLowerCase().includes(kw))
    return inTitle || inTags
  })
})

const allSelected = computed(() => filteredDocs.value.length > 0 && filteredDocs.value.every(d => selectedIds.value.includes(d.id)))

async function load() {
  loading.value = true
  try {
    const r = await api.listKnowledge()
    docs.value = r.items || []
    // 清理已不存在的选中项
    selectedIds.value = selectedIds.value.filter(id => docs.value.some(d => d.id === id))
  } catch {
    // 全局拦截器已提示
  } finally {
    loading.value = false
  }
}

function toggleSelect(id) {
  const i = selectedIds.value.indexOf(id)
  if (i >= 0) selectedIds.value.splice(i, 1)
  else selectedIds.value.push(id)
}
function toggleSelectAll(e) {
  if (e.target.checked) selectedIds.value = filteredDocs.value.map(d => d.id)
  else selectedIds.value = []
}

function openDetail(d) { detailDoc.value = d }
function closeDetail() { detailDoc.value = null }

// P1-04：定位到目标文档——命中后打开详情并滚动到其列表行
async function focusDocIfNeeded() {
  if (!focusDocId.value || focusDone) return
  focusDone = true
  const d = docs.value.find((x) => x.id === focusDocId.value)
  if (!d) return
  detailDoc.value = d
  await nextTick()
  document.getElementById(`doc-${d.id}`)?.scrollIntoView({ behavior: 'smooth', block: 'center' })
}

async function create() {
  error.value = ''
  if (!form.title.trim() || !form.content.trim()) {
    error.value = '标题与内容不能为空'
    toast.warning('标题与内容不能为空')
    return
  }
  submitting.value = true
  try {
    const fd = new FormData()
    fd.append('title', form.title)
    fd.append('content', form.content)
    fd.append('doc_type', form.doc_type)
    if (form.doc_version) fd.append('doc_version', form.doc_version)
    if (form.tags) {
      fd.append('tags', form.tags)
      const names = form.tags.split(',').map(s => s.trim()).filter(Boolean)
      const colors = {}
      names.forEach(n => { colors[n] = form.tagColor })
      fd.append('tag_colors', JSON.stringify(colors))
    }
    await api.createKnowledge(fd)
    form.title = ''
    form.content = ''
    form.doc_type = 'manual'
    form.doc_version = ''
    form.tags = defaultKbTags.value.join(',')
    form.tagColor = 'primary'
    toast.success('知识文档已导入')
    await load()
  } catch (e) {
    error.value = e.response?.data?.detail || String(e)
  } finally {
    submitting.value = false
  }
}

async function remove(id) {
  const ok = await confirmDialog({ title: '删除文档', message: '确定删除该知识文档吗？删除后不可恢复。', confirmText: '删除', danger: true })
  if (!ok) return
  try {
    await api.deleteKnowledge(id)
    toast.success('文档已删除')
    await load()
  } catch {
    // 全局拦截器已提示
  }
}

// 批量删除：一次请求批量端点，返回成功/失败明细（N-3）
async function batchRemove() {
  if (!selectedIds.value.length) { toast.warning('请先选择文档'); return }
  const ok = await confirmDialog({
    title: '批量删除', message: `确定删除选中的 ${selectedIds.value.length} 篇文档吗？删除后不可恢复。`,
    confirmText: '删除', danger: true,
  })
  if (!ok) return
  try {
    const r = await api.batchDeleteKnowledge([...selectedIds.value])
    const failed = r.failed || []
    if (failed.length) {
      toast.warning(`已删除 ${(r.deleted || []).length} 篇，失败 ${failed.length} 篇：${failed.map(f => f.reason).join('、')}`)
    } else {
      toast.success(`已删除 ${(r.deleted || []).length} 篇文档`)
    }
    selectedIds.value = []
    await load()
  } catch {
    // 全局拦截器已提示
  }
}

// 批量打标签：一次请求批量端点并持久化，返回失败清单（P1-03 / N-3）
async function applyBatchTags() {
  const names = batchTags.value.split(',').map(s => s.trim()).filter(Boolean)
  if (!names.length) { toast.warning('请输入要批量添加的标签'); return }
  if (!selectedIds.value.length) { toast.warning('请先选择文档'); return }
  const colors = {}
  names.forEach(n => { colors[n] = 'primary' })
  try {
    const r = await api.batchUpdateKnowledgeTags([...selectedIds.value], names, colors, 'add')
    const failed = r.failed || []
    if (failed.length) {
      toast.warning(`已更新 ${(r.updated || []).length} 篇，失败 ${failed.length} 篇：${failed.map(f => f.reason).join('、')}`)
    } else {
      toast.success(`已为 ${(r.updated || []).length} 篇文档持久化标签`)
    }
    batchTags.value = ''
    await load()
  } catch {
    // 全局拦截器已提示
  }
}

function formatTime(s) { return s ? s.replace('T', ' ').slice(0, 19) : '-' }

onMounted(async () => {
  setPageTitle('私有知识库管理')
  setBreadcrumb([{ label: '首页', to: '/' }, { label: '私有知识库管理' }])
  await load()
  await focusDocIfNeeded()
})

// 同一页面内再次从搜索跳转时，同步筛选词与定位目标
watch(() => route.query, (q) => {
  if (q.q !== undefined) docKeyword.value = String(q.q)
  if (q.doc !== undefined) {
    focusDocId.value = String(q.doc)
    focusDone = false
  }
  focusDocIfNeeded()
})
</script>

<style scoped>
.p1-page { display: flex; flex-direction: column; gap: var(--section-gap); }

/* ① 检索 */
.search-row { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.search-input { flex: 1; min-width: 220px; }
.search-count { font-size: 12px; color: var(--text-secondary); }
.tag-filter { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; margin-top: 12px; }
.tf-label { font-size: 12px; color: var(--text-secondary); }
.tf-chip {
  border: 1px solid var(--border); background: var(--card-bg); color: var(--text-secondary);
  cursor: pointer; padding: 3px 12px; border-radius: 999px; font-size: 12px;
  transition: all var(--dur-2) var(--ease);
}
.tf-chip:hover { border-color: var(--primary); color: var(--primary); }
.tf-chip.on { background: var(--primary); color: #fff; border-color: var(--primary); }

/* ② 导入网格 */
.import-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: var(--inner-gap);
  margin-top: 12px;
}
.field { display: flex; flex-direction: column; gap: 6px; }
.field-full { grid-column: 1 / -1; }
.import-action { display: flex; align-items: center; gap: 14px; }
.color-picker { display: flex; gap: 8px; align-items: center; height: 38px; }
.color-dot {
  width: 22px; height: 22px; border-radius: 50%;
  border: 2px solid transparent; cursor: pointer; padding: 0;
  transition: transform 0.15s ease;
}
.color-dot.on { border-color: var(--text-primary); transform: scale(1.12); }

/* ③ 列表 */
.list-head {
  display: flex; align-items: center; justify-content: space-between;
  gap: 12px; flex-wrap: wrap; margin-bottom: 14px;
}
.list-head .card-title { margin-bottom: 0; }
.batch-bar { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.select-all { display: flex; align-items: center; gap: 4px; font-size: 12px; color: var(--text-secondary); white-space: nowrap; }
.select-all input, .row-check { width: auto; }
.batch-input { width: 160px; padding: 6px 10px; font-size: 12px; }
.sel-count { font-size: 12px; color: var(--text-secondary); }

.doc-list { display: flex; flex-direction: column; gap: 10px; }
.doc-row {
  display: flex; align-items: center; gap: 12px;
  border: 1px solid var(--border); border-radius: var(--radius-sm);
  padding: 12px 14px; background: var(--card-bg);
  transition: border-color 0.2s ease, box-shadow 0.2s ease;
}
.doc-row:hover { border-color: var(--primary-light); box-shadow: var(--shadow-sm); }
.doc-row.selected { border-color: var(--primary); background: var(--primary-soft); }
.doc-row.focus-flash { border-color: var(--primary); box-shadow: 0 0 0 3px var(--primary-soft); }
.row-check { flex-shrink: 0; }
.doc-main { flex: 1; min-width: 0; }
.doc-head { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.doc-title { font-size: 15px; font-weight: 600; color: var(--text-primary); }
.doc-meta { font-size: 12px; color: var(--text-secondary); margin-top: 6px; }
.doc-actions { display: flex; gap: 8px; flex-shrink: 0; }

.err-text { color: var(--danger-strong); font-size: 13px; }

/* 详情弹窗：外壳/关闭/动画交由 BaseDialog；此处仅保留仍在使用的标签样式（P2-14：清理旧弹窗残留样式） */
.ekb-modal-tags { display: flex; gap: 8px; flex-wrap: wrap; margin: 12px 0 16px; }
.sub-title { font-size: 16px; font-weight: 500; color: var(--text-primary); margin: 18px 0 10px; }

/* Markdown 预览样式（scoped 下用 :deep 穿透 v-html） */
.ekb-markdown { font-size: 14px; line-height: 1.8; color: var(--text-primary); word-break: break-word; }
.ekb-markdown :deep(.md-h) { margin: 14px 0 8px; font-weight: 600; }
.ekb-markdown :deep(h1) { font-size: 20px; }
.ekb-markdown :deep(h2) { font-size: 18px; }
.ekb-markdown :deep(h3) { font-size: 16px; }
.ekb-markdown :deep(.md-p) { margin: 8px 0; }
.ekb-markdown :deep(.md-ul) { padding-left: 20px; margin: 8px 0; }
.ekb-markdown :deep(.md-ul li) { margin: 4px 0; }
.ekb-markdown :deep(.md-pre) {
  background: var(--border-soft); border-radius: var(--radius-sm);
  padding: 12px; overflow-x: auto; font-size: 12.5px; line-height: 1.6;
  white-space: pre-wrap; word-break: break-word;
}
.ekb-markdown :deep(code) {
  background: var(--border-soft); border-radius: 4px; padding: 1px 5px; font-size: 12.5px;
}

</style>