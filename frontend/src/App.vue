<template>
  <!-- 渲染错误兜底页：渲染阶段异常导致页面残缺时展示，提供重载入口（普通异常仍走 Toast） -->
  <div v-if="fatalError" class="fatal-page">
    <div class="fatal-card">
      <div class="fatal-icon">⚠️</div>
      <div class="fatal-title">页面渲染发生异常</div>
      <div class="fatal-msg">{{ fatalError }}</div>
      <button class="btn btn-primary" @click="reloadPage">重新加载页面</button>
    </div>
  </div>

  <div v-else class="layout">
    <!-- 全屏环境光背景（三层 radial 渐变 + #fx 粒子） -->
    <AuroraBackground />
    <!-- 左侧导航：固定通用导航 + 身份动态导航（支持折叠 / 移动端抽屉） -->
    <Sidebar
      :collapsed="collapsed"
      :mobile-open="mobileOpen"
      @toggle-collapse="toggleCollapse"
      @close-mobile="mobileOpen = false"
    />

    <!-- 移动端抽屉遮罩 -->
    <div v-if="mobileOpen" class="drawer-overlay" @click="mobileOpen = false"></div>

    <!-- 主区 -->
    <div class="main-area">
      <header class="topbar">
        <div class="topbar-left">
          <!-- 移动端汉堡按钮 -->
          <button class="menu-btn" title="打开导航" @click="mobileOpen = true">
            <span></span><span></span><span></span>
          </button>
          <div>
            <h1>CodeLens 代码审查工作台</h1>
            <div class="topbar-sub kicker"><span class="dot"></span><span class="grad-text">多智能体 · 证据绑定 · 独立核验</span></div>
          </div>
        </div>
        <div class="topbar-right">
          <button class="topbar-help" aria-label="全局搜索" title="搜索 (Ctrl+K)" @click="openSearch"><AppIcon name="search" :size="16" /></button>
          <button class="topbar-help" aria-label="帮助中心" title="帮助中心 (?)" @click="goHelp">?</button>
          <NotificationBell />
          <!-- 常驻身份标签：点击重新唤起身份选择弹窗 -->
          <IdentityTag @switch="showIdentityModal = true" />
        </div>
      </header>

      <main class="main-content">
        <div class="page-container" :class="{ 'page-container--wide': isWidePage }">
          <!-- 面包屑：由各页面通过 setBreadcrumb 注入 -->
          <Breadcrumb v-if="breadcrumbItems.length" :items="breadcrumbItems" />
          <!-- 身份切换时视图平滑过渡（禁止生硬闪烁） -->
          <router-view v-slot="{ Component }">
            <transition name="fade" mode="out-in">
              <!-- M-03：以路由 path 为 key，同组件换参数（详情/报告/对比等）时强制重建并重新加载，避免显示旧数据 -->
              <component :is="Component" :key="$route.path" />
            </transition>
          </router-view>
        </div>
      </main>

      <!-- 居中页脚：Apache 2.0 免责声明 -->
      <footer class="app-footer">
        Apache License 2.0 · 仅做只读审查，不修改用户源码 · 证据核验失败的结论自动降级为假设
      </footer>
    </div>

    <!-- 身份选择弹窗：首次进入或点击标签切换时唤起 -->
    <IdentityModal
      :visible="showIdentityModal"
      @close="showIdentityModal = false"
      @confirmed="onIdentityConfirmed"
    />

    <!-- 全局反馈层 -->
    <ToastHost />
    <ConfirmHost />
    <!-- 新手引导（首次自动 / 设置页可重播） -->
    <OnboardingTour />
    <!-- 全局搜索命令面板（⌘/Ctrl+K） -->
    <SearchPalette />
  </div>
</template>

<script setup>
// 根组件：布局 + 身份选择 + 全局折叠/通知/面包屑/Toast/确认
import { ref, computed, watch, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import Sidebar from './components/Sidebar.vue'
import IdentityModal from './components/IdentityModal.vue'
import IdentityTag from './components/IdentityTag.vue'
import NotificationBell from './components/NotificationBell.vue'
import ToastHost from './components/ToastHost.vue'
import ConfirmHost from './components/ConfirmHost.vue'
import Breadcrumb from './components/Breadcrumb.vue'
import { initIdentity, hasIdentity } from './composables/useIdentity'
import { breadcrumbItems, clearBreadcrumb } from './composables/useBreadcrumb'
import { fatalError } from './composables/useFatalError'
import OnboardingTour from './components/OnboardingTour.vue'
import SearchPalette from './components/SearchPalette.vue'
import AppIcon from './components/AppIcon.vue'
import AuroraBackground from './components/AuroraBackground.vue'
import { useKeyboardShortcuts } from './composables/useKeyboardShortcuts'
import { startOnboarding, hasCompletedOnboarding } from './composables/useOnboarding'

const route = useRoute()
const router = useRouter()
// 实验文档知识提纲等长文档页：容器宽屏自适应，取消固定窄宽限制
const isWidePage = computed(() => route.path.startsWith('/exp-outline'))
const showIdentityModal = ref(false)
const collapsed = ref(false)
const mobileOpen = ref(false)

// v3.0：全局键盘快捷键（? / Ctrl+/ 打开帮助中心）
useKeyboardShortcuts()
function goHelp() { router.push('/help') }
function openSearch() { window.dispatchEvent(new CustomEvent('codelens:open-search')) }
// 首次进入（无引导记录且已有身份）时自动启动新手引导
function maybeStartOnboarding() {
  if (!hasCompletedOnboarding() && hasIdentity.value) {
    setTimeout(() => startOnboarding(), 400)
  }
}

const SIDEBAR_KEY = 'codelens_sidebar_collapsed'

function toggleCollapse() {
  collapsed.value = !collapsed.value
  try {
    localStorage.setItem(SIDEBAR_KEY, collapsed.value ? '1' : '0')
  } catch {
    /* 忽略持久化失败 */
  }
}

// 路由切换：关闭移动抽屉并清空旧面包屑（页面 onMounted 会重新注入）
watch(() => route.fullPath, () => {
  mobileOpen.value = false
  clearBreadcrumb()
})

onMounted(() => {
  // 初始化身份（从 localStorage 读取）
  initIdentity()
  if (!hasIdentity.value) showIdentityModal.value = true
  else maybeStartOnboarding()
  // 恢复侧栏折叠偏好
  try {
    collapsed.value = localStorage.getItem(SIDEBAR_KEY) === '1'
  } catch {
    /* 忽略 */
  }
})

function onIdentityConfirmed() {
  // 身份已写入，弹窗已关闭，视图自动响应；随后视情况启动新手引导
  maybeStartOnboarding()
}

// 渲染错误兜底页：重新加载整个页面以恢复
function reloadPage() {
  window.location.reload()
}
</script>

<style scoped>
.fatal-page {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 100vh;
  background: var(--bg-page);
  padding: 24px;
}
.fatal-card {
  max-width: 560px;
  width: 100%;
  background: var(--card-bg);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  box-shadow: var(--shadow);
  padding: 32px;
  text-align: center;
}
.fatal-icon { font-size: 40px; }
.fatal-title {
  font-size: 18px;
  font-weight: 600;
  color: var(--text-primary);
  margin: 12px 0 8px;
}
.fatal-msg {
  font-size: 13px;
  color: var(--text-secondary);
  background: var(--border-soft);
  border-radius: var(--radius-sm);
  padding: 12px;
  margin-bottom: 20px;
  word-break: break-all;
  text-align: left;
}
.topbar-left {
  display: flex;
  align-items: center;
  gap: 12px;
  min-width: 0;
}
.topbar-right {
  display: flex;
  align-items: center;
  gap: 12px;
}
.topbar-help {
  width: 32px; height: 32px; border-radius: 50%;
  border: 1px solid var(--border); background: var(--card-bg);
  color: var(--text-secondary); font-size: 15px; font-weight: 700;
  cursor: pointer; line-height: 1;
  transition: all var(--dur-2) var(--ease);
}
.topbar-help:hover { background: var(--primary-soft); color: var(--primary); border-color: var(--primary-light); }
/* 移动端汉堡按钮 */
.menu-btn {
  display: none;
  flex-direction: column;
  justify-content: center;
  gap: 4px;
  width: 38px;
  height: 38px;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  background: var(--card-bg);
  cursor: pointer;
  padding: 0 9px;
}
.menu-btn span {
  display: block;
  height: 2px;
  background: var(--text-primary);
  border-radius: 2px;
}
.drawer-overlay {
  position: fixed;
  inset: 0;
  background: var(--mask-bg);
  z-index: 1900;
}
@media (max-width: 768px) {
  .menu-btn { display: flex; }
}
</style>