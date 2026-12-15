<!-- 项目详情页：项目信息 + 历史任务（筛选/搜索/取消/归档/归档折叠） -->
<template>
  <div>
    <!-- 项目信息 -->
    <div class="card">
      <div class="flex-between">
        <div>
          <div class="card-title"><span class="title-bar"></span>项目详情</div>
          <div class="proj-info" v-if="project">
            <span class="proj-name">{{ project.name }}</span>
            <span class="tag tag-primary">{{ project.language || '未指定' }}</span>
            <span class="text-faint">创建于 {{ formatTime(project.created_at) }}</span>
          </div>
          <div class="text-faint" style="margin-top:6px" v-if="project">
            ID: <code class="id-code">{{ project.id }}</code>
          </div>
        </div>
        <div class="flex gap-8">
          <button class="btn btn-secondary btn-sm" @click="$router.push('/')">← 返回项目列表</button>
          <button class="btn btn-primary btn-sm" @click="$router.push(`/projects/${projectId}/new-task`)">
            发起新任务 →
          </button>
        </div>
      </div>
      <div v-if="project?.description" class="text-sub" style="margin-top:10px">
        {{ project.description }}
      </div>
    </div>

    <!-- 历史任务列表 -->
    <div class="card">
      <div class="card-title"><span class="title-bar"></span>历史任务（{{ activeTasks.length }}）</div>

      <!-- 筛选 / 搜索工具栏 -->
      <div class="filter-bar">
        <select v-model="statusFilter" class="filter-select">
          <option value="">全部状态</option>
          <option value="queued">排队中</option>
          <option value="running">运行中</option>
          <option value="partial_success">部分成功</option>
          <option value="succeeded">成功</option>
          <option value="failed">失败</option>
          <option value="cancelled">已取消</option>
        </select>
        <input v-model="keyword" class="filter-input" placeholder="按分析目标搜索" />
        <select v-model="sortOrder" class="filter-select">
          <option value="desc">最新在前</option>
          <option value="asc">最早在前</option>
        </select>
      </div>

      <SkeletonBlock v-if="loading" variant="task-list" :count="3" />

      <EmptyState
        v-else-if="filteredActive.length === 0"
        icon="📋"
        :title="activeTasks.length === 0 ? '该项目暂无任务' : '没有符合条件的任务'"
        :desc="activeTasks.length === 0 ? '发起第一个审查任务，开始代码分析' : '尝试调整筛选条件或搜索关键词'"
        action-text="发起审查任务"
        @action="$router.push(`/projects/${projectId}/new-task`)"
      />

      <div v-else class="task-list">
        <div v-for="t in filteredActive" :key="t.id" :id="'task-' + t.id" class="task-card" :class="{ 'focus-flash': focusTaskId === t.id }">
          <div class="tc-head">
            <StatusTag :status="t.status" :show-suffix="true" />
            <span class="text-faint">{{ formatTime(t.created_at) }}</span>
          </div>
          <div class="tc-goal">{{ t.goal || '（未填写分析目标）' }}</div>
          <div class="tc-id">ID: <code class="id-code">{{ t.id }}</code></div>
          <div v-if="t.error_message" class="tc-err">{{ t.error_message }}</div>
          <div class="tc-actions">
            <button class="btn btn-secondary btn-sm" @click="$router.push(`/tasks/${t.id}/run`)">查看运行页</button>
            <button class="btn btn-primary btn-sm" @click="$router.push(`/tasks/${t.id}/report`)">查看报告</button>
            <button
              class="btn btn-secondary btn-sm"
              @click="$router.push(`/projects/${projectId}/new-task?goal=${encodeURIComponent(t.goal || '')}`)"
            >重新执行</button>
            <button
              class="btn btn-secondary btn-sm"
              :disabled="!canCancel(t) || busyId === t.id"
              :title="canCancel(t) ? '取消该任务' : '仅排队中/运行中的任务可取消'"
              @click="onCancel(t)"
            >取消</button>
            <button class="btn btn-ghost btn-sm" :disabled="busyId === t.id" @click="onArchive(t, true)">归档</button>
          </div>
        </div>
      </div>

      <!-- 归档任务折叠查看 -->
      <div v-if="archivedTasks.length" class="archived-toggle" role="button" tabindex="0" @click="showArchived = !showArchived" @keydown.enter="showArchived = !showArchived" @keydown.space.prevent="showArchived = !showArchived">
        <span>📦 已归档任务（{{ archivedTasks.length }}）</span>
        <span>{{ showArchived ? '▾' : '▸' }}</span>
      </div>
      <div v-if="showArchived && archivedTasks.length" class="task-list archived-list">
        <div v-for="t in archivedTasks" :key="t.id" :id="'task-' + t.id" class="task-card archived" :class="{ 'focus-flash': focusTaskId === t.id }">
          <div class="tc-head">
            <StatusTag :status="t.status" :show-suffix="true" />
            <span class="archived-mark">📦 已归档</span>
            <span class="text-faint">{{ formatTime(t.created_at) }}</span>
          </div>
          <div class="tc-goal">{{ t.goal || '（未填写分析目标）' }}</div>
          <div class="tc-actions">
            <button class="btn btn-secondary btn-sm" @click="$router.push(`/tasks/${t.id}/run`)">查看运行页</button>
            <button class="btn btn-secondary btn-sm" :disabled="busyId === t.id" @click="onArchive(t, false)">取消归档</button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, nextTick } from 'vue'
import { useRoute } from 'vue-router'
import api from '../api'
import StatusTag from '../components/StatusTag.vue'
import EmptyState from '../components/EmptyState.vue'
import SkeletonBlock from '../components/SkeletonBlock.vue'
import { useToast } from '../composables/useToast'
import { confirmDialog } from '../composables/useConfirm'
import { setBreadcrumb } from '../composables/useBreadcrumb'
import { usePolling } from '../composables/usePolling'
import { setPageTitle } from '../utils/title'

const route = useRoute()

const projectId = route.params.projectId
const project = ref(null)
const tasks = ref([])
const loading = ref(true)
const statusFilter = ref('')
const keyword = ref('')
const sortOrder = ref('desc')
const showArchived = ref(false)
const busyId = ref('')
const toast = useToast()


// 搜索定位（N-1）：?task=<id> 时滚动并高亮目标任务
const focusTaskId = ref(String(route.query.task || ''))
let focusDone = false

// N-5：统一轮询（8s 兜底；页面隐藏时自动跳过）
const poll = usePolling(() => load(true), 8000)

async function focusTaskIfNeeded() {
  if (!focusTaskId.value || focusDone) return
  focusDone = true
  showArchived.value = true
  await nextTick()
  document.getElementById(`task-${focusTaskId.value}`)
    ?.scrollIntoView({ behavior: 'smooth', block: 'center' })
}

const activeTasks = computed(() => tasks.value.filter(t => !t.archived))
const archivedTasks = computed(() => tasks.value.filter(t => t.archived))

const filteredActive = computed(() => {
  let list = activeTasks.value
  if (statusFilter.value) list = list.filter(t => t.status === statusFilter.value)
  const kw = keyword.value.trim().toLowerCase()
  if (kw) list = list.filter(t => String(t.goal || '').toLowerCase().includes(kw))
  const sorted = [...list].sort((a, b) => {
    const ta = new Date(a.created_at || 0).getTime()
    const tb = new Date(b.created_at || 0).getTime()
    return sortOrder.value === 'asc' ? ta - tb : tb - ta
  })
  return sorted
})

function canCancel(t) {
  return ['queued', 'running'].includes(t.status)
}

async function load(silent = false) {
  if (!silent) loading.value = true
  try {
    const [ps, ts] = await Promise.all([
      api.listProjects().then(list => list.find(p => p.id === projectId) || null),
      api.listTasks(projectId, true),
    ])
    project.value = ps
    tasks.value = ts
    if (ps) {
      setBreadcrumb([{ label: '首页', to: '/' }, { label: `项目 · ${ps.name}` }])
      setPageTitle('项目详情', ps.name)
    }
  } catch {
    // 全局拦截器已提示
  } finally {
    loading.value = false
  }
  await focusTaskIfNeeded()
}

async function onCancel(t) {
  const ok = await confirmDialog({ title: '取消任务', message: '确定取消该任务吗？取消后不可恢复。', confirmText: '取消任务', danger: true })
  if (!ok) return
  busyId.value = t.id
  try {
    await api.cancelTask(t.id)
    toast.success('任务已取消')
    await load(true)
  } catch {
    // 全局拦截器已提示
  } finally {
    busyId.value = ''
  }
}

async function onArchive(t, archived) {
  const ok = await confirmDialog({
    title: archived ? '归档任务' : '取消归档',
    message: archived ? '归档后该任务将在归档区折叠显示。' : '确定将该任务恢复为正常显示？',
    confirmText: archived ? '归档' : '恢复',
    danger: false,
  })
  if (!ok) return
  busyId.value = t.id
  try {
    await api.archiveTask(t.id, archived)
    toast.success(archived ? '任务已归档' : '任务已恢复')
    await load(true)
  } catch {
    // 全局拦截器已提示
  } finally {
    busyId.value = ''
  }
}

function formatTime(s) { return s ? s.replace('T', ' ').slice(0, 19) : '-' }

onMounted(() => {
  load()
  poll.start()
})
</script>

<style scoped>
.proj-info { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.proj-name { font-size: 16px; font-weight: 600; color: var(--text); }
.id-code {
  font-family: ui-monospace, Consolas, monospace;
  font-size: 11px;
  background: var(--border-soft);
  padding: 2px 6px;
  border-radius: 4px;
  color: var(--text-sub);
  word-break: break-all;
}
.filter-bar {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
  margin-bottom: 14px;
}
.filter-select, .filter-input {
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 8px 12px;
  font-size: 13px;
  background: var(--card-bg);
  color: var(--text-primary);
}
.filter-select { width: auto; min-width: 120px; }
.filter-input { flex: 1; min-width: 160px; }
.task-list { display: flex; flex-direction: column; gap: 12px; }
.task-card {
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 14px;
  background: var(--card);
  transition: box-shadow 0.15s;
}
.task-card:hover { box-shadow: var(--shadow); }
.task-card.focus-flash {
  border-color: var(--primary);
  box-shadow: 0 0 0 3px var(--primary-soft);
}
.task-card.archived { background: var(--border-soft); opacity: 0.72; }
.task-card.archived:hover { opacity: 1; }
.archived-mark { font-size: 12px; color: var(--text-secondary); }
.tc-head { display: flex; align-items: center; justify-content: space-between; margin-bottom: 8px; }
.tc-goal { font-size: 14px; color: var(--text); font-weight: 500; margin-bottom: 6px; }
.tc-id { font-size: 12px; color: var(--text-sub); margin-bottom: 8px; }
.tc-err {
  font-size: 12px;
  color: var(--danger-strong);
  background: var(--danger-bg);
  padding: 6px 10px;
  border-radius: var(--radius-sm);
  margin-bottom: 8px;
}
.tc-actions { display: flex; gap: 8px; flex-wrap: wrap; }
.archived-toggle {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 16px;
  padding: 10px 12px;
  background: var(--border-soft);
  border-radius: var(--radius-sm);
  font-size: 13px;
  color: var(--text-secondary);
  cursor: pointer;
}
.archived-list { margin-top: 12px; }
</style>