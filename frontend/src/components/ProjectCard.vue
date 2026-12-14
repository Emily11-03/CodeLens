<!-- 标准化项目卡片（排版重排）
  信息层级：名称加粗 + 右上状态标签靠右 → 语言/创建时间 → 最近任务目标 → 底部按钮右对齐
-->
<template>
  <div class="project-card">
    <!-- 名称（加粗）+ 右侧最近任务状态标签靠右 -->
    <div class="pc-head">
      <div class="pc-name" role="button" tabindex="0" :title="project.name" v-tooltip="project.name" @click="goDetail" @keydown.enter="goDetail" @keydown.space.prevent="goDetail">{{ project.name }}</div>
      <StatusTag v-if="recentTask" :status="recentTask.status" :show-suffix="false" />
      <span v-else class="tag tag-muted">暂无任务</span>
    </div>

    <!-- 语言标签 + 创建时间 -->
    <div class="pc-meta">
      <span class="tag tag-primary">{{ project.language || '未指定' }}</span>
      <span class="pc-time">创建于 {{ formatTime(project.created_at) }}</span>
    </div>

    <!-- 最近任务目标 -->
    <div class="pc-recent" v-if="recentTask">
      <span class="pc-recent-label">最近任务</span>
      <button class="pc-recent-btn" @click="goRun">
        <span class="pc-recent-goal" v-tooltip="recentTask.goal || '-'">{{ recentTask.goal || '-' }}</span>
      </button>
    </div>
    <div class="pc-recent is-empty" v-else>
      <span class="pc-recent-empty">尚无审查任务，点击「发起审查任务」开始</span>
    </div>

    <!-- 底部按钮右对齐 -->
    <div class="pc-foot">
      <button class="btn btn-secondary btn-sm" @click="goDetail">项目详情</button>
      <button class="btn btn-primary btn-sm" @click="goNewTask">发起审查任务</button>
    </div>
  </div>
</template>

<script setup>
import { useRouter } from 'vue-router'
import StatusTag from './StatusTag.vue'

const props = defineProps({
  project: { type: Object, required: true },
  recentTask: { type: Object, default: null },
})

const router = useRouter()

function goDetail() {
  router.push(`/projects/${props.project.id}`)
}
function goRun() {
  if (props.recentTask) router.push(`/tasks/${props.recentTask.id}/run`)
}
function goNewTask() {
  router.push(`/projects/${props.project.id}/new-task`)
}
function formatTime(s) {
  if (!s) return '-'
  return s.replace('T', ' ').slice(0, 19)
}
</script>

<style scoped>
.project-card {
  background: var(--card-bg);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 18px;
  box-shadow: var(--shadow-sm);
  transition: box-shadow 0.2s ease, transform 0.2s ease, border-color 0.2s ease;
  display: flex;
  flex-direction: column;
  height: 200px;
}
.project-card:hover {
  box-shadow: var(--shadow-hover);
  transform: translateY(-2px);
  border-color: var(--primary-light);
}
.pc-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}
.pc-name {
  font-size: 16px;
  font-weight: 700;
  color: var(--text-primary);
  cursor: pointer;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  transition: color 0.2s ease;
}
.pc-name:hover { color: var(--primary); }
.pc-meta {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-top: 10px;
}
.pc-time {
  font-size: 12px;
  color: var(--text-secondary);
}
.pc-recent {
  margin-top: 12px;
  padding: 8px 10px;
  background: var(--border-soft);
  border-radius: var(--radius-sm);
  display: flex;
  align-items: center;
  gap: 8px;
  min-height: 40px;
}
.pc-recent.is-empty { justify-content: center; }
.pc-recent-label {
  font-size: 11px;
  color: var(--text-secondary);
  flex-shrink: 0;
}
.pc-recent-btn {
  display: flex;
  align-items: center;
  gap: 6px;
  background: transparent;
  border: none;
  cursor: pointer;
  padding: 0;
  text-align: left;
  flex: 1;
  min-width: 0;
}
.pc-recent-goal {
  font-size: 12px;
  color: var(--text-secondary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  flex: 1;
  transition: color 0.2s ease;
}
.pc-recent-btn:hover .pc-recent-goal { color: var(--primary); }
.pc-recent-empty {
  font-size: 12px;
  color: var(--text-faint);
}
.pc-foot {
  margin-top: auto;
  display: flex;
  justify-content: flex-end;
  gap: 8px;
}
</style>