<!-- 首页 / 项目管理
  结构：
  ① 身份横幅（柔和渐变）
  ② 仪表盘统计卡
  ③ 快捷操作区：通用卡（固定顺序）+ 身份专属卡（按 customOrder 排序，跟侧栏拖拽同步）
  ④ 新建项目（独立卡片）
  ⑤ 项目列表卡片网格（key 使用项目唯一 id）
  闪烁修复：仅首屏显示 loading；数据比对无变化不赋值；请求序号防竞态；开发环境埋点。
-->
<template>
  <div class="home-root">
    <!-- ① 身份引导横幅 -->
    <div class="banner-card card grad-border">
      <div class="banner-icon"><AppIcon :name="currentIdentity?.svg || 'sparkles'" :size="26" /></div>
      <div class="banner-body">
        <div class="kicker" style="margin-bottom:6px"><span class="dot"></span><span class="grad-text">AI 代码审查 · 证据驱动</span></div>
        <div class="banner-title">{{ currentIdentity?.label || '通用模式' }} · 工作台</div>
        <div class="banner-desc">{{ identityConfig.banner }}</div>
      </div>
    </div>

    <!-- V-03：从零开始 3 步引导（首屏可发现性） -->
    <div class="card quickstart-card">
      <div class="qs-step"><span class="qs-num">1</span> 创建项目并上传源码</div>
      <span class="qs-arrow">→</span>
      <div class="qs-step"><span class="qs-num">2</span> 发起审查任务</div>
      <span class="qs-arrow">→</span>
      <div class="qs-step"><span class="qs-num">3</span> 查看证据化报告</div>
      <router-link to="/help" class="qs-help">查看帮助 →</router-link>
    </div>

    <!-- ② 仪表盘统计卡 -->
    <div class="stats-grid">
      <div v-for="s in stats" :key="s.key" class="stat-card" v-tooltip="s.tip">
        <div class="stat-icon"><AppIcon :name="s.icon" :size="22" /></div>
        <div class="stat-body">
          <div class="stat-value">{{ s.value }}</div>
          <div class="stat-label">{{ s.label }}</div>
        </div>
      </div>
    </div>

    <!-- ③ 快捷操作区 -->
    <div class="section">
      <div class="section-head">
        <span class="title-bar"></span>
        <span class="section-title">快捷操作</span>
      </div>
      <div class="quick-grid">
        <QuickCard
          v-for="qa in quickCards"
          :key="qa.key"
          :icon="qa.icon"
          :title="qa.title"
          :desc="qa.desc"
          :to="qa.to"
          @click="onQuickClick"
        />
      </div>
    </div>

    <!-- ④ 新建项目（独立卡片） -->
    <div class="section">
      <div class="section-head">
        <span class="title-bar"></span>
        <span class="section-title">新建项目</span>
      </div>
      <div class="card create-card">
        <div class="create-form">
          <div class="form-field">
            <label class="aux-text">项目名称</label>
            <input v-model="newName" ref="nameInput" placeholder="例如：demo-project" />
          </div>
          <div class="form-field">
            <label class="aux-text">主语言（可选）</label>
            <input v-model="newLang" placeholder="python" />
          </div>
          <div class="form-field">
            <label class="aux-text">项目描述（可选）</label>
            <input v-model="newDesc" placeholder="一句话描述项目用途" />
          </div>
          <button
            class="btn btn-primary create-btn"
            :class="{ 'is-loading': creating }"
            :disabled="!newName || creating"
            @click="createProject"
          >
            <span v-if="creating" class="btn-spinner"></span>
            {{ creating ? '创建中…' : '创建项目' }}
          </button>
        </div>
      </div>
    </div>

    <!-- 批量发起审查（F-07） -->
    <div class="section">
      <div class="section-head">
        <span class="title-bar"></span>
        <span class="section-title">批量发起审查</span>
      </div>
      <div class="card">
        <p class="text-sub" style="margin-bottom:10px">勾选多个项目，用同一审查目标批量创建任务（一次请求完成，失败项会列出）。</p>
        <div class="batch-projects">
          <button
            v-for="p in projects"
            :key="p.id"
            type="button"
            class="batch-chip"
            :class="{ on: batchIds.includes(p.id) }"
            @click="toggleBatch(p.id)"
          >{{ p.name }}</button>
          <span v-if="!projects.length" class="text-faint">暂无项目可批量审查</span>
        </div>
        <div class="batch-row">
          <input v-model="batchGoal" placeholder="批量审查目标（如：审查硬编码密钥与异常处理）" />
          <button class="btn btn-primary" :disabled="!batchIds.length || !batchGoal.trim() || batchSubmitting" @click="runBatch">
            {{ batchSubmitting ? '批量发起中…' : `批量发起（${batchIds.length}）` }}
          </button>
        </div>
      </div>
    </div>

    <!-- ⑤ 项目列表 -->
    <div class="section">
      <div class="section-head">
        <span class="title-bar"></span>
        <span class="section-title">项目列表</span>
      </div>

      <div v-if="loading" class="loading-wrap">
        <SkeletonBlock variant="project-grid" :count="3" />
      </div>

      <EmptyState
        v-else-if="projects.length === 0"
        icon="📁"
        title="暂无项目"
        desc="在上方创建第一个项目，开始代码审查"
        action-text="创建第一个项目"
        @action="focusCreate"
      />

      <div v-else class="project-grid">
        <ProjectCard
          v-for="p in projects"
          :key="p.id"
          :project="p"
          :recent-task="recentTaskOf(p.id)"
        />
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import api from '../api'
import QuickCard from '../components/QuickCard.vue'
import ProjectCard from '../components/ProjectCard.vue'
import EmptyState from '../components/EmptyState.vue'
import SkeletonBlock from '../components/SkeletonBlock.vue'
import AppIcon from '../components/AppIcon.vue'
import { currentIdentity } from '../composables/useIdentity'
import {
  getIdentityConfig, getOrderedIdentityNav, CARD_META, COMMON_QUICK_CARDS, orderVersion,
} from '../composables/useIdentityConfig'
import { useToast } from '../composables/useToast'
import { setBreadcrumb } from '../composables/useBreadcrumb'
import { usePolling } from '../composables/usePolling'

const router = useRouter()
const toast = useToast()

const projects = ref([])
const allTasks = ref([])
const kbCount = ref(0)
const loading = ref(true)
const hasLoaded = ref(false)
const creating = ref(false)
const newName = ref('')
const newLang = ref('')
const newDesc = ref('')
const nameInput = ref(null)

const identityConfig = computed(() => getIdentityConfig(currentIdentity.value?.key))

// 快捷卡：通用卡固定顺序 + 身份专属卡按 customOrder 排序（orderVersion 变化即时刷新）
const quickCards = computed(() => {
  orderVersion.value // 依赖排序版本
  const nav = getOrderedIdentityNav(currentIdentity.value?.key)
  const identityCards = nav.map((n) => {
    const meta = CARD_META[n.key]
    return meta ? { ...meta, key: n.key } : { key: n.key, icon: n.icon, title: n.label, desc: '', to: n.to }
  })
  return [...COMMON_QUICK_CARDS, ...identityCards]
})

// 仪表盘统计
const stats = computed(() => [
  { key: 'projects', icon: 'folder', label: '项目总数', value: projects.value.length, tip: '当前工作台全部项目数量' },
  {
    key: 'running', icon: 'clock', label: '运行中任务',
    value: allTasks.value.filter(t => ['queued', 'running'].includes(t.status)).length,
    tip: '排队中 / 运行中的任务数量',
  },
  {
    key: 'pending', icon: 'shield-alert', label: '待核验 Finding',
    value: allTasks.value.filter(t => t.status === 'partial_success').length,
    tip: '部分成功任务通常存在证据待人工复核（按任务数近似统计）',
  },
  { key: 'kb', icon: 'book-open', label: '知识库文档', value: kbCount.value, tip: '私有知识库已导入文档数量' },
])

// N-5：统一轮询（8s 兜底；页面隐藏时自动跳过）
const poll = usePolling(() => load('poll'), 8000)
let reqSeq = 0

// 稳定的内容比对（避免无变化时整体替换触发重渲染）
function arraysEqual(a, b) {
  try {
    return JSON.stringify(a) === JSON.stringify(b)
  } catch {
    return false
  }
}

// 统一列表拉取：请求序号防竞态（丢弃过期响应）+ 数据比对（无变化不赋值）+ 仅首屏 loading
async function load(source = 'init') {
  const my = ++reqSeq
  if (!hasLoaded.value) loading.value = true
  try {
    const [ps, ts, kb] = await Promise.all([
      api.listProjects(),
      api.listTasks().catch(() => []),
      api.listKnowledge().catch(() => ({ items: [] })),
    ])
    if (my !== reqSeq) return // 过期请求，丢弃，避免旧数据覆盖新数据
    if (!arraysEqual(projects.value, ps)) projects.value = ps
    if (!arraysEqual(allTasks.value, ts)) allTasks.value = ts
    const cnt = (kb.items || []).length
    if (kbCount.value !== cnt) kbCount.value = cnt
    if (import.meta.env.DEV) {
      // 调试埋点：标注本次更新的来源与规模，便于复现定位
      console.debug('[ProjectList] load source=', source, 'projects=', ps.length, 'tasks=', ts.length)
    }
  } catch {
    // 全局拦截器已提示网络/接口异常
  } finally {
    if (my === reqSeq) {
      hasLoaded.value = true
      loading.value = false
    }
  }
}

// 取项目最近一条任务（allTasks 已按 created_at desc 排序）
function recentTaskOf(projectId) {
  return allTasks.value.find(t => t.project_id === projectId) || null
}

async function createProject() {
  if (creating.value) return
  creating.value = true
  try {
    const form = new FormData()
    form.append('name', newName.value)
    if (newLang.value) form.append('language', newLang.value)
    if (newDesc.value) form.append('description', newDesc.value)
    await api.createProject(form)
    newName.value = ''
    newLang.value = ''
    newDesc.value = ''
    toast.success('项目创建成功')
    await load('create')
  } catch {
    // 全局拦截器已提示
  } finally {
    creating.value = false
  }
}

function focusCreate() {
  if (nameInput.value) nameInput.value.focus()
}

// F-07：批量发起审查
const batchIds = ref([])
const batchGoal = ref('')
const batchSubmitting = ref(false)
function toggleBatch(id) {
  const i = batchIds.value.indexOf(id)
  if (i >= 0) batchIds.value.splice(i, 1)
  else batchIds.value.push(id)
}
async function runBatch() {
  const g = batchGoal.value.trim()
  if (!batchIds.value.length || !g || batchSubmitting.value) return
  batchSubmitting.value = true
  try {
    // N-3：一次请求批量创建，返回成功/失败明细
    const r = await api.batchCreateTasks([...batchIds.value], g)
    const ok = (r.created || []).length
    const failed = r.failed || []
    if (failed.length) {
      const names = failed.map((f) => {
        const p = projects.value.find((x) => x.id === f.project_id)
        return `${p?.name || f.project_id}（${f.reason}）`
      })
      toast.warning(`批量发起完成：成功 ${ok} 个，失败 ${failed.length} 个：${names.join('、')}`)
    } else {
      toast.success(`批量发起完成：成功 ${ok} 个`)
    }
    batchIds.value = []
  } catch {
    // 全局拦截器已提示
  } finally {
    batchSubmitting.value = false
  }
  await load('batch')
}

// 快捷操作点击：直接路由跳转
function onQuickClick({ to }) {
  if (to) router.push(to)
}

onMounted(() => {
  setBreadcrumb([{ label: '工作台首页' }])
  load('init')
  // 轮询刷新项目/任务状态（仅数据变化才更新，避免闪烁）
  poll.start()
})
</script>

<style scoped>
.home-root { display: flex; flex-direction: column; gap: var(--section-gap); }
.banner-card {
  display: flex; align-items: center; gap: 16px;
  background: linear-gradient(135deg, var(--primary-soft) 0%, var(--card-bg) 72%);
  border: 1px solid var(--primary-light);
}
.banner-icon { font-size: 36px; flex-shrink: 0; }
.banner-title { font-size: 18px; font-weight: 600; color: var(--primary); }
.banner-desc { font-size: 14px; color: var(--text-secondary); margin-top: 4px; }

.stats-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: var(--section-gap); }
.stat-card {
  display: flex; align-items: center; gap: 14px;
  background: var(--card-bg); border: 1px solid var(--border); border-radius: var(--radius);
  padding: 16px 18px; box-shadow: var(--shadow-sm);
  transition: box-shadow 0.2s ease, transform 0.2s ease, border-color 0.2s ease;
  cursor: default;
}
.stat-card:hover { box-shadow: var(--shadow-hover); transform: translateY(-2px); border-color: var(--primary-light); }
.stat-icon { font-size: 26px; flex-shrink: 0; }
.stat-value { font-size: 22px; font-weight: 700; color: var(--primary); line-height: 1.1; }
.stat-label { font-size: 12px; color: var(--text-secondary); margin-top: 4px; }

.section { display: flex; flex-direction: column; gap: var(--inner-gap); }
.section-head { display: flex; align-items: center; gap: 8px; }
.title-bar { width: 3px; height: 14px; background: var(--primary); border-radius: 2px; }

.quick-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: var(--section-gap); }

.create-card { margin-bottom: 0; }
.create-form { display: flex; align-items: flex-end; gap: var(--section-gap); flex-wrap: wrap; }
.form-field { flex: 1; min-width: 200px; display: flex; flex-direction: column; gap: 6px; }
.create-btn { flex-shrink: 0; height: 38px; }

.project-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: var(--section-gap); }
.quickstart-card { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; background: var(--primary-soft); border-color: var(--primary-light); }
.qs-step { display: inline-flex; align-items: center; gap: 8px; font-size: 13px; color: var(--text-primary); }
.qs-num {
  width: 20px; height: 20px; border-radius: 50%; background: var(--primary); color: #fff;
  font-size: 12px; font-weight: 700; display: inline-flex; align-items: center; justify-content: center;
}
.qs-arrow { color: var(--text-faint); }
.qs-help { margin-left: auto; font-size: 13px; color: var(--primary); text-decoration: none; font-weight: 600; }
.qs-help:hover { text-decoration: underline; }
.batch-projects { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 12px; }
.batch-chip {
  border: 1px solid var(--border); background: var(--card-bg); color: var(--text-secondary);
  cursor: pointer; padding: 5px 12px; border-radius: 999px; font-size: 13px;
  transition: all var(--dur-2) var(--ease);
}
.batch-chip:hover { border-color: var(--primary); color: var(--primary); }
.batch-chip.on { background: var(--primary); color: #fff; border-color: var(--primary); }
.batch-row { display: flex; gap: 12px; flex-wrap: wrap; align-items: center; }
.batch-row input { flex: 1; min-width: 240px; }
</style>