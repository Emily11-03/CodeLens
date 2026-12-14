<!-- 侧边导航（分组 + 专属功能拖拽排序）
  - 【通用导航】commonNav：项目列表 / 私有知识库管理 / 大模型提示词优化 —— 固定顺序，禁止拖拽
  - 分割线
  - 【身份专属功能】identityNav：按当前身份渲染，可在本分组内拖拽排序（持久化），禁止与通用分组互相拖拽
  - 导航点击为纯路由跳转；折叠与移动端抽屉适配
-->
<template>
  <aside class="sidebar" :class="{ collapsed, 'mobile-open': mobileOpen }">
    <div class="sidebar-brand">
      <div class="logo ai-logo">
        <span class="ai-halo"></span>
        <svg viewBox="0 0 24 24" class="ai-star" aria-hidden="true">
          <defs>
            <linearGradient id="aiGrad" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0" stop-color="#6f80e2" />
              <stop offset="0.52" stop-color="#9a7ed6" />
              <stop offset="1" stop-color="#e08fb0" />
            </linearGradient>
          </defs>
          <path d="M12 1.5 L13.8 10.2 L22.5 12 L13.8 13.8 L12 22.5 L10.2 13.8 L1.5 12 L10.2 10.2 Z" fill="url(#aiGrad)" />
        </svg>
      </div>
      <div class="brand-text">
        <div class="brand-name">CodeLens</div>
        <div class="brand-sub">代码审查工作台</div>
      </div>
    </div>

    <div class="nav-scroll">
      <!-- 通用导航（固定，不可拖拽） -->
      <div class="nav-section-label">通用导航</div>
      <router-link
        v-for="item in commonNav"
        :key="item.key"
        :to="item.to"
        class="nav-item"
        :title="item.label"
        :exact-active-class="item.to === '/' ? 'router-link-active' : ''"
        active-class="router-link-active"
        @click="$emit('close-mobile')"
      >
        <span class="nav-icon"><AppIcon :name="item.icon" :size="16" /></span>
        <span class="nav-label">{{ item.label }}</span>
      </router-link>

      <!-- 分割线 -->
      <div class="nav-divider"></div>

      <!-- 身份专属功能（可拖拽排序） -->
      <div class="nav-section-label">
        身份专属功能<span v-if="identityLabel" class="nav-section-sub"> · {{ identityLabel }}</span>
        <span class="drag-tip">可拖拽排序</span>
      </div>
      <template v-if="localNav.length">
        <router-link
          v-for="(item, idx) in localNav"
          :key="item.key"
          :to="item.to"
          class="nav-item nav-item-drag"
          :class="{ dragging: dragIndex === idx, 'drag-over': overIndex === idx && dragIndex !== idx && dragIndex !== -1 }"
          :title="item.label"
          :draggable="true"
          :exact-active-class="item.to === '/' ? 'router-link-active' : ''"
          active-class="router-link-active"
          @dragstart="onDragStart(idx, $event)"
          @dragover="onDragOver(idx, $event)"
          @drop.prevent="onDrop(idx)"
          @dragend="onDragEnd"
          @click="$emit('close-mobile')"
        >
          <span class="nav-icon"><AppIcon :name="item.icon" :size="16" /></span>
          <span class="nav-label">{{ item.label }}</span>
          <span class="drag-handle" title="拖拽排序">⋮⋮</span>
        </router-link>
      </template>
      <div v-else class="nav-empty">请选择身份以查看专属功能</div>

      <!-- 帮助与反馈入口（v3.0） -->
      <div class="nav-divider"></div>
      <router-link to="/help" class="nav-item" title="帮助与反馈" @click="$emit('close-mobile')">
        <span class="nav-icon">?</span>
        <span class="nav-label">帮助与反馈</span>
      </router-link>
      <router-link to="/recycle-bin" class="nav-item" title="回收站" @click="$emit('close-mobile')">
        <span class="nav-icon"><AppIcon name="rotate-ccw" :size="16" /></span>
        <span class="nav-label">回收站</span>
      </router-link>
    </div>

    <div class="sidebar-footer">
      <button
        class="collapse-btn"
        :title="collapsed ? '展开侧栏' : '折叠侧栏'"
        @click="$emit('toggle-collapse')"
      >
        {{ collapsed ? '»' : '«' }}
      </button>
      <div class="footer-text">
        Apache-2.0<br />
        openJiuwen WorkSwarm
      </div>
    </div>
  </aside>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { currentIdentity } from '../composables/useIdentity'
import { commonNav, getOrderedIdentityNav, setCustomOrder, orderVersion } from '../composables/useIdentityConfig'
import { useToast } from '../composables/useToast'
import AppIcon from './AppIcon.vue'

defineProps({
  collapsed: { type: Boolean, default: false },
  mobileOpen: { type: Boolean, default: false },
})
defineEmits(['toggle-collapse', 'close-mobile'])

const toast = useToast()
const identityLabel = computed(() => currentIdentity.value?.label || '')

// 本地可变列表（用于拖拽即时反馈）
const localNav = ref([])
const dragIndex = ref(-1)
const overIndex = ref(-1)

function reloadNav() {
  localNav.value = getOrderedIdentityNav(currentIdentity.value?.key)
}

// 身份变化或排序版本变化时刷新（排序保存在别处/自身保存后同步）
watch([() => currentIdentity.value?.key, orderVersion], reloadNav, { immediate: true })

// 阻止通用导航被拖入专属分组：仅专属项有拖拽处理
function onDragStart(idx, e) {
  dragIndex.value = idx
  overIndex.value = idx
  if (e.dataTransfer) {
    e.dataTransfer.effectAllowed = 'move'
    try { e.dataTransfer.setData('text/plain', String(idx)) } catch { /* ignore */ }
  }
}
function onDragOver(idx, e) {
  if (dragIndex.value < 0) return // 非本组拖拽（如通用项）不处理
  e.preventDefault()
  if (e.dataTransfer) e.dataTransfer.dropEffect = 'move'
  overIndex.value = idx
}
function onDrop(idx) {
  if (dragIndex.value < 0) return
  const from = dragIndex.value
  const to = idx
  if (from === to) { resetDrag(); return }
  const arr = [...localNav.value]
  const [moved] = arr.splice(from, 1)
  arr.splice(to, 0, moved)
  localNav.value = arr
  setCustomOrder(currentIdentity.value?.key, arr.map((x) => x.key))
  resetDrag()
  toast.success('功能顺序已保存')
}
function onDragEnd() { resetDrag() }
function resetDrag() { dragIndex.value = -1; overIndex.value = -1 }
</script>

<style scoped>
.sidebar {
  width: 232px;
  background: var(--card-bg);
  border-right: 1px solid var(--border);
  padding: 20px 14px;
  display: flex;
  flex-direction: column;
  position: sticky;
  top: 0;
  height: 100vh;
  flex-shrink: 0;
  transition: width 0.25s cubic-bezier(0.4, 0, 0.2, 1), transform 0.25s cubic-bezier(0.4, 0, 0.2, 1), padding 0.25s ease;
}
.sidebar.collapsed { width: 64px; padding: 20px 8px; }
.sidebar.collapsed .brand-text,
.sidebar.collapsed .nav-label,
.sidebar.collapsed .nav-section-label,
.sidebar.collapsed .nav-empty,
.sidebar.collapsed .drag-handle,
.sidebar.collapsed .footer-text { display: none; }
.sidebar.collapsed .sidebar-brand { justify-content: center; }
.sidebar.collapsed .nav-item { justify-content: center; padding: 9px 0; }

.sidebar-brand {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 6px 8px 18px;
  border-bottom: 1px solid var(--border-soft);
  margin-bottom: 8px;
}
.sidebar-brand .logo {
  width: 34px;
  height: 34px;
  border-radius: 9px;
  background: linear-gradient(135deg, var(--primary), var(--primary-dark));
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  font-weight: 700;
  font-size: 16px;
  flex-shrink: 0;
}
.brand-text { line-height: 1.25; }
.brand-name { font-size: 15px; font-weight: 600; color: var(--text-primary); }
.brand-sub { font-size: 11px; color: var(--text-secondary); }

.nav-scroll { flex: 1; overflow-y: auto; min-height: 0; }
.nav-section-label {
  font-size: 11px;
  color: var(--text-secondary);
  padding: 14px 10px 6px;
  letter-spacing: 0.5px;
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}
.nav-section-sub { color: var(--text-faint); }
.drag-tip { margin-left: auto; font-size: 10px; color: var(--text-faint); font-weight: 400; }
.nav-divider { height: 1px; background: var(--border-soft); margin: 6px 10px; }
.sidebar.collapsed .nav-divider { margin: 6px 4px; }
.nav-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 9px 10px;
  border-radius: var(--radius-sm);
  color: var(--text-secondary);
  text-decoration: none;
  font-size: 13.5px;
  transition: background 0.18s ease, color 0.18s ease;
  margin-bottom: 2px;
}
.nav-item:hover { background: var(--border-soft); color: var(--text-primary); }
.nav-item.router-link-active { background: var(--primary-soft); color: var(--primary); font-weight: 600; }

/* 可拖拽项 */
.nav-item-drag { cursor: grab; position: relative; }
.nav-item-drag:active { cursor: grabbing; }
.nav-item-drag.dragging { opacity: 0.45; }
.nav-item-drag.drag-over {
  box-shadow: inset 0 2px 0 var(--primary);
  background: var(--primary-soft);
}
.drag-handle {
  margin-left: auto;
  font-size: 11px;
  letter-spacing: -2px;
  color: var(--text-faint);
  opacity: 0;
  transition: opacity 0.15s ease;
  flex-shrink: 0;
}
.nav-item-drag:hover .drag-handle { opacity: 0.7; }

.nav-icon { width: 18px; text-align: center; font-size: 15px; flex-shrink: 0; }
.nav-label { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.nav-empty { font-size: 12px; color: var(--text-faint); padding: 8px 10px; }
.sidebar-footer {
  margin-top: auto;
  padding: 12px 4px 4px;
  border-top: 1px solid var(--border-soft);
  display: flex;
  align-items: center;
  gap: 8px;
}
.collapse-btn {
  width: 28px; height: 28px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border);
  background: var(--card-bg);
  color: var(--text-secondary);
  cursor: pointer;
  font-size: 13px;
  flex-shrink: 0;
  transition: all 0.2s ease;
}
.collapse-btn:hover { background: var(--primary-soft); color: var(--primary); border-color: var(--primary-light); }
.footer-text { font-size: 11px; color: var(--text-secondary); line-height: 1.6; }

/* 移动端：抽屉弹出 */
@media (max-width: 768px) {
  .sidebar {
    position: fixed;
    left: 0;
    top: 0;
    z-index: 2000;
    transform: translateX(-100%);
    box-shadow: var(--shadow-md);
  }
  .sidebar.mobile-open { transform: translateX(0); }
  .sidebar.collapsed { width: 232px; padding: 20px 14px; }
  .sidebar.collapsed .brand-text,
  .sidebar.collapsed .nav-label,
  .sidebar.collapsed .nav-section-label,
  .sidebar.collapsed .footer-text { display: block; }
  .sidebar.collapsed .nav-item { justify-content: flex-start; padding: 9px 10px; }
  .sidebar.collapsed .sidebar-brand { justify-content: flex-start; }
}

/* 视觉方案：AI 渐变 logo（SVG 四角星 + conic 旋转光晕） */
.ai-logo { position: relative; background: transparent; overflow: visible; }
.ai-logo .ai-halo {
  position: absolute; inset: -3px; border-radius: 50%;
  background: conic-gradient(from 0deg, #6f80e2, #9a7ed6, #e08fb0, #6f80e2);
  filter: blur(4px); opacity: 0.85;
  animation: ai-spin 6s linear infinite;
}
.ai-logo .ai-star {
  position: relative; z-index: 1; width: 22px; height: 22px;
  filter: drop-shadow(0 0 4px rgba(154, 126, 214, 0.7));
}
@keyframes ai-spin { to { transform: rotate(360deg); } }

/* 导航当前项：渐变胶囊 */
.nav-item.router-link-active {
  background: var(--grad);
  color: #fff;
  font-weight: 600;
  box-shadow: 0 2px 10px -2px rgba(154, 126, 214, 0.55);
}
.nav-item.router-link-active .nav-icon { color: #fff; }
</style>