<!-- 全局搜索页（P2-2/P2-10）：/search?q=，调用后端聚合搜索（项目/任务/知识库内容），结果可精确跳转。 -->
<template>
  <div class="search-page">
    <div class="card">
      <div class="card-title"><span class="title-bar"></span>全局搜索</div>
      <div class="search-row">
        <input v-model="q" placeholder="搜索项目 / 任务 / 知识库文档" @keyup.enter="doSearch" />
        <button class="btn btn-primary" :disabled="loading" @click="doSearch">{{ loading ? '搜索中…' : '搜索' }}</button>
      </div>
    </div>

    <div class="card" v-if="loading"><SkeletonBlock variant="card" :rows="4" /></div>
    <template v-else>
      <div class="card">
        <div class="card-title"><span class="title-bar"></span>项目（{{ res.projects.length }}）</div>
        <div v-if="res.projects.length" class="res-list">
          <router-link v-for="p in res.projects" :key="p.id" class="res-item" :to="projectTarget(p.id, { q })"><AppIcon name="folder" :size="15" /> {{ p.name }}</router-link>
        </div>
        <EmptyState v-else kind="no-result" icon="📁" title="无匹配项目" desc="换个关键词试试" />
      </div>
      <div class="card">
        <div class="card-title"><span class="title-bar"></span>任务（{{ res.tasks.length }}）</div>
        <div v-if="res.tasks.length" class="res-list">
          <router-link v-for="t in res.tasks" :key="t.id" class="res-item" :to="taskTarget(t.id, { q })"><AppIcon name="file-text" :size="15" /> {{ (t.goal || t.id).slice(0, 50) }}</router-link>
        </div>
        <EmptyState v-else kind="no-result" icon="🗂️" title="无匹配任务" desc="换个关键词试试" />
      </div>
      <div class="card">
        <div class="card-title"><span class="title-bar"></span>知识库文档（{{ res.documents.length }}）</div>
        <div v-if="res.documents.length" class="res-list">
          <router-link v-for="d in res.documents" :key="d.id" class="res-item" :to="knowledgeTarget(d.id, d.title, q)"><AppIcon name="lock" :size="15" /> {{ d.title }}</router-link>
        </div>
        <EmptyState v-else kind="no-result" icon="📚" title="无匹配文档" desc="换个关键词试试" />
      </div>
    </template>
  </div>
</template>

<script setup>
import { ref, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import api from '../api'
import EmptyState from '../components/EmptyState.vue'
import SkeletonBlock from '../components/SkeletonBlock.vue'
import AppIcon from '../components/AppIcon.vue'
import { setBreadcrumb } from '../composables/useBreadcrumb'
import { setPageTitle } from '../utils/title'
import { projectTarget, taskTarget, knowledgeTarget } from '../utils/searchNav'

const route = useRoute()
const router = useRouter()
const q = ref(String(route.query.q || ''))
const loading = ref(false)
const res = ref({ projects: [], tasks: [], documents: [] })

async function doSearch() {
  loading.value = true
  try {
    res.value = await api.globalSearch(q.value)
  } catch {
    res.value = { projects: [], tasks: [], documents: [] }
  } finally {
    loading.value = false
  }
  if (String(route.query.q || '') !== q.value) router.replace({ query: { q: q.value } })
}

onMounted(() => {
  setPageTitle('全局搜索')
  setBreadcrumb([{ label: '首页', to: '/' }, { label: '全局搜索' }])
  if (q.value) doSearch()
})
watch(() => route.query.q, (v) => {
  if (v !== undefined) { q.value = String(v); doSearch() }
})
</script>

<style scoped>
.search-page { display: flex; flex-direction: column; gap: var(--section-gap); }
.search-row { display: flex; gap: 10px; margin-top: 8px; }
.search-row input { flex: 1; }
.res-list { display: flex; flex-direction: column; gap: 6px; }
.res-item { display: inline-flex; align-items: center; gap: 8px; padding: 8px 10px; border-radius: var(--radius-sm); color: var(--text-primary); text-decoration: none; font-size: 14px; }
.res-item:hover { background: var(--primary-soft); }
</style>