<!-- 报告对比视图：同项目两次任务报告对比（复用 /tasks/{id}/diff 稳定指纹比对） -->
<template>
  <div class="compare-page">
    <div class="card">
      <div class="card-title"><span class="title-bar"></span>报告对比</div>
      <p class="text-sub">基于稳定指纹比对两次运行：识别「新增 / 删除 / 变更」的问题，用于结论回归验证。</p>
      <div class="cmp-picker" v-if="candidates.length">
        <div class="field">
          <label class="aux-text">对比基线任务（基准版本）</label>
          <select v-model="compareTo">
            <option v-for="t in candidates" :key="t.id" :value="t.id">
              {{ t.id.slice(0, 8) }} · {{ formatTime(t.created_at) }} · {{ t.status }}
            </option>
          </select>
        </div>
        <button class="btn btn-primary" :disabled="!compareTo || loading" @click="loadDiff">开始对比</button>
      </div>
    </div>

    <!-- 图例说明 -->
    <div class="card legend-card">
      <div class="card-title"><span class="title-bar"></span>图例说明</div>
      <div class="legend">
        <span class="legend-item"><i class="lg lg-baseline"></i>基准版本：{{ (compareTo || '').slice(0, 8) || '—' }}</span>
        <span class="legend-item"><i class="lg lg-new"></i>新版本：{{ taskId.slice(0, 8) }}</span>
        <span class="legend-divider"></span>
        <span class="legend-item"><i class="lg lg-add"></i>新增（绿色）</span>
        <span class="legend-item"><i class="lg lg-del"></i>删除（红色）</span>
        <span class="legend-item"><i class="lg lg-change"></i>变更（黄色）</span>
      </div>
    </div>

    <div class="card sev-filter-card">
      <div class="card-title"><span class="title-bar"></span>按严重级别筛选</div>
      <div class="sev-filter">
        <button class="sev-chip" :class="{ on: !sevFilter }" @click="sevFilter = ''">全部</button>
        <button v-for="s in sevOptions" :key="s" class="sev-chip" :class="{ on: sevFilter === s }" @click="sevFilter = s">{{ s }}</button>
      </div>
    </div>

    <div v-if="loading" class="card"><SkeletonBlock variant="card" :rows="5" /></div>

    <EmptyState
      v-else-if="!loading && candidates.length === 0"
      icon="🔀"
      title="暂无可对比的历史任务"
      desc="同一项目至少需要两次任务才能进行报告对比"
      action-text="返回任务运行页"
      :action-to="`/tasks/${taskId}/run`"
    />

    <template v-else-if="diff && diff.summary">
      <div class="card">
        <div class="card-title"><span class="title-bar"></span>对比概览</div>
        <div class="cmp-summary">
          <div class="cmp-item added"><div class="cmp-val">{{ diff.summary.added }}</div><div class="cmp-label">新增</div></div>
          <div class="cmp-item gone"><div class="cmp-val">{{ diff.summary.disappeared }}</div><div class="cmp-label">删除（已消失）</div></div>
          <div class="cmp-item changed"><div class="cmp-val">{{ diff.summary.persisted }}</div><div class="cmp-label">变更（仍存在）</div></div>
        </div>
        <div class="text-faint" style="margin-top:10px">
          基准版本：{{ (diff.compare_to || '').slice(0, 8) }} · 新版本：{{ taskId.slice(0, 8) }}
        </div>
      </div>

      <div class="card" v-if="diff.added.length">
        <div class="card-title"><span class="title-bar"></span>新增问题（绿色）</div>
        <div v-for="f in filterSev(diff.added)" :key="f.id" class="cmp-row added">+ {{ f.title }} <span class="tag tag-muted">{{ f.severity }}</span></div>
      </div>
      <div class="card" v-if="diff.disappeared.length">
        <div class="card-title"><span class="title-bar"></span>删除问题（红色）</div>
        <div v-for="f in filterSev(diff.disappeared)" :key="f.id" class="cmp-row gone">− {{ f.title }} <span class="tag tag-muted">{{ f.severity }}</span></div>
      </div>
      <div class="card" v-if="diff.persisted.length">
        <div class="card-title"><span class="title-bar"></span>变更 / 仍存在问题（黄色）</div>
        <div v-for="f in filterSev(diff.persisted)" :key="f.id" class="cmp-row persisted">= {{ f.title }} <span class="tag tag-muted">{{ f.severity }}</span></div>
      </div>
    </template>

    <div v-else-if="diff && diff.note" class="card"><EmptyState icon="🔀" title="暂无可对比数据" :desc="diff.note" /></div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import api from '../api'
import EmptyState from '../components/EmptyState.vue'
import SkeletonBlock from '../components/SkeletonBlock.vue'
import { setBreadcrumb } from '../composables/useBreadcrumb'

const route = useRoute()
const taskId = route.params.taskId
const candidates = ref([])
const compareTo = ref('')
const diff = ref(null)
const loading = ref(true)
const sevFilter = ref('')
const sevOptions = ['info', 'low', 'medium', 'high', 'critical']
function filterSev(list) {
  return sevFilter.value ? (list || []).filter(f => f.severity === sevFilter.value) : (list || [])
}

function formatTime(s) { return s ? s.replace('T', ' ').slice(0, 16) : '-' }

async function loadDiff() {
  loading.value = true
  try {
    diff.value = await api.getDiff(taskId, compareTo.value)
  } catch {
    diff.value = null
  } finally {
    loading.value = false
  }
}

onMounted(async () => {
  setBreadcrumb([
    { label: '首页', to: '/' },
    { label: `任务 ${taskId.slice(0, 8)}`, to: `/tasks/${taskId}/run` },
    { label: '报告对比' },
  ])
  try {
    const task = await api.getTask(taskId)
    const tasks = await api.listTasks(task.project_id)
    candidates.value = tasks.filter(t => t.id !== taskId)
    if (candidates.value.length) {
      compareTo.value = candidates.value[0].id
      await loadDiff()
    } else {
      loading.value = false
    }
  } catch {
    loading.value = false
  }
})
</script>

<style scoped>
.compare-page { display: flex; flex-direction: column; gap: var(--section-gap); }
.cmp-picker { display: flex; align-items: flex-end; gap: var(--inner-gap); flex-wrap: wrap; margin-top: 12px; }
.field { display: flex; flex-direction: column; gap: 6px; flex: 1; min-width: 220px; }
/* 图例 */
.legend { display: flex; align-items: center; flex-wrap: wrap; gap: 16px; font-size: 13px; color: var(--text-secondary); }
.legend-item { display: inline-flex; align-items: center; gap: 6px; }
.legend-divider { width: 1px; height: 16px; background: var(--border); }
.lg { width: 14px; height: 14px; border-radius: 4px; display: inline-block; }
.lg-baseline { background: var(--border); }
.lg-new { background: var(--primary-light); border: 1px solid var(--primary); }
.lg-add { background: var(--success); }
.lg-del { background: var(--danger); }
.lg-change { background: var(--warning); }
/* 概览 */
.cmp-summary { display: grid; grid-template-columns: repeat(3, 1fr); gap: var(--inner-gap); }
.cmp-item { text-align: center; padding: 16px; border-radius: var(--radius-sm); border: 1px solid var(--border); }
.cmp-item.added { border-color: var(--success); }
.cmp-item.gone { border-color: var(--danger); }
.cmp-item.changed { border-color: var(--warning); }
.cmp-val { font-size: 26px; font-weight: 700; }
.cmp-item.added .cmp-val { color: var(--success); }
.cmp-item.gone .cmp-val { color: var(--danger); }
.cmp-item.changed .cmp-val { color: var(--warning); }
.cmp-label { font-size: 12px; color: var(--text-secondary); margin-top: 4px; }
.cmp-row {
  padding: 10px 12px;
  border-radius: var(--radius-sm);
  margin-bottom: 8px;
  font-size: 13px;
  display: flex;
  align-items: center;
  gap: 8px;
  justify-content: space-between;
}
.cmp-row.added { background: var(--ok-bg); }
.cmp-row.gone { background: var(--danger-bg); }
.cmp-row.persisted { background: var(--warn-bg); }
.sev-filter-card .card-title { margin-bottom: 10px; }
.sev-filter { display: flex; gap: 8px; flex-wrap: wrap; }
.sev-chip { border: 1px solid var(--border); background: var(--card-bg); color: var(--text-secondary); cursor: pointer; padding: 3px 14px; border-radius: 999px; font-size: 12px; }
.sev-chip:hover { border-color: var(--primary); color: var(--primary); }
.sev-chip.on { background: var(--primary); color: #fff; border-color: var(--primary); }
</style>