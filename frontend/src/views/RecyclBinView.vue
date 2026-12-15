<!-- 回收站（F-09）：展示已归档任务，可恢复；「彻底删除」已实现且不可恢复（P2-12）。
  说明：归档/取消归档复用 POST /tasks/{id}/archive；彻底删除复用 DELETE /tasks/{id}（级联清理）。
-->
<template>
  <div class="recycle-page">
    <div class="card">
      <div class="card-title"><span class="title-bar"></span>回收站（已归档任务）</div>
      <p class="text-sub">{{ recycleNotice }}</p>
    </div>
    <div class="card">
      <div class="card-title"><span class="title-bar"></span>已归档任务（{{ archivedTasks.length }}）</div>
      <SkeletonBlock v-if="loading" variant="task-list" :count="2" />
      <EmptyState
        v-else-if="!archivedTasks.length"
        icon="📥"
        kind="no-result"
        title="回收站为空"
        desc="被归档的任务会出现在这里，可随时恢复"
      />
      <div v-else class="rc-list">
        <div v-for="t in archivedTasks" :key="t.id" class="rc-row">
          <div class="rc-main">
            <span class="rc-goal">{{ t.goal || '(无审查目标)' }}</span>
            <span class="tag tag-muted">{{ statusLabel(t.status) }}</span>
            <span class="text-faint">{{ formatTime(t.created_at) }}</span>
          </div>
          <div class="rc-actions">
            <button class="btn btn-secondary btn-sm" @click="restore(t.id)">恢复</button>
            <button class="btn btn-danger btn-sm" @click="hardDelete(t.id)">彻底删除</button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import api from '../api'
import EmptyState from '../components/EmptyState.vue'
import SkeletonBlock from '../components/SkeletonBlock.vue'
import { CAPABILITY } from '../config/capabilities'
import { useToast } from '../composables/useToast'
import { confirmDialog } from '../composables/useConfirm'
import { setBreadcrumb } from '../composables/useBreadcrumb'
import { setPageTitle } from '../utils/title'

const toast = useToast()
const recycleNotice = CAPABILITY.recycle.notice
const tasks = ref([])
const loading = ref(true)
const archivedTasks = computed(() => tasks.value.filter((t) => t.archived))

const STATUS_LABEL = {
  queued: '排队中', running: '运行中', succeeded: '已完成',
  partial_success: '部分成功', failed: '失败', cancelled: '已取消',
}
function statusLabel(s) { return STATUS_LABEL[s] || s || '-' }
function formatTime(s) { return s ? s.replace('T', ' ').slice(0, 19) : '-' }

async function load() {
  loading.value = true
  try {
    tasks.value = await api.listTasks(null, true)
  } catch { /* 全局拦截器已提示 */ } finally {
    loading.value = false
  }
}

async function restore(id) {
  try {
    await api.archiveTask(id, false)
    toast.success('任务已恢复到任务列表')
    await load()
  } catch { /* 全局拦截器已提示 */ }
}

async function hardDelete(id) {
  const ok = await confirmDialog({ title: '彻底删除任务', message: '删除后不可恢复，确认彻底删除？', danger: true, confirmText: '彻底删除' })
  if (!ok) return
  try {
    await api.deleteTask(id)
    toast.success('已彻底删除任务')
    await load()
  } catch { /* 全局拦截器已提示 */ }
}

onMounted(() => {
  setPageTitle('回收站')
  setBreadcrumb([{ label: '首页', to: '/' }, { label: '回收站' }])
  load()
})
</script>

<style scoped>
.recycle-page { display: flex; flex-direction: column; gap: var(--section-gap); }
.rc-list { display: flex; flex-direction: column; gap: 10px; }
.rc-row {
  display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap;
  border: 1px solid var(--border); border-radius: var(--radius-sm); padding: 12px 14px;
}
.rc-main { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; min-width: 0; }
.rc-goal { font-size: 14px; color: var(--text-primary); font-weight: 500; }
.rc-actions { display: flex; gap: 8px; flex-shrink: 0; }
</style>