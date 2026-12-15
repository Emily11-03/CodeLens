<!-- 个人设置页：默认身份 / 日志滚动偏好 / 演示模式 / 外观偏好（主题·密度）/ 默认知识库标签 / 本地数据清理 -->
<template>
  <div class="settings-page">
    <div class="card">
      <div class="card-title"><span class="title-bar"></span>个人设置</div>
      <p class="text-sub">以下设置仅保存在本地浏览器 localStorage，不影响任何业务数据与他人视图。</p>
    </div>

    <div class="card">
      <div class="card-title"><span class="title-bar"></span>默认身份</div>
      <div class="id-grid">
        <button
          v-for="id in IDENTITIES"
          :key="id.key"
          type="button"
          class="id-card"
          :class="{ active: currentIdentity?.key === id.key }"
          :aria-pressed="currentIdentity?.key === id.key"
          @click="chooseIdentity(id.key)"
        >
          <div class="id-ic"><AppIcon :name="id.svg || 'info'" :size="24" /></div>
          <div class="id-label">{{ id.label }}</div>
          <div v-if="currentIdentity?.key === id.key" class="id-check">✓ 当前</div>
        </button>
      </div>
      <p class="text-faint" style="margin-top:10px">选择后写入本地存储，下次进入自动选中该身份。</p>
    </div>

    <!-- 外观偏好：主题 + 卡片密度 -->
    <div class="card">
      <div class="card-title"><span class="title-bar"></span>外观偏好</div>
      <div class="pref-block">
        <div class="pref-label">界面主题</div>
        <div class="seg">
          <button class="seg-btn" :class="{ active: theme === 'light' }" @click="chooseTheme('light')">浅色模式</button>
          <button class="seg-btn" :class="{ active: theme === 'eye' }" @click="chooseTheme('eye')">护眼模式</button>
          <button class="seg-btn" :class="{ active: theme === 'dark' }" @click="chooseTheme('dark')">暗色模式</button>
        </div>
      </div>
      <div class="pref-block">
        <div class="pref-label">卡片密度</div>
        <div class="seg">
          <button class="seg-btn" :class="{ active: density === 'standard' }" @click="chooseDensity('standard')">标准</button>
          <button class="seg-btn" :class="{ active: density === 'compact' }" @click="chooseDensity('compact')">紧凑</button>
        </div>
      </div>
    </div>

    <!-- 默认知识库标签预设 -->
    <div class="card">
      <div class="card-title"><span class="title-bar"></span>默认知识库标签预设</div>
      <p class="text-sub">导入知识文档时自动预填这些标签（逗号分隔），可作为常用标签集合。</p>
      <div class="kb-tags-row">
        <input v-model="kbTagsInput" placeholder="如：安全,规范,性能" />
        <button class="btn btn-primary" @click="saveKbTags">保存预设</button>
      </div>
    </div>

    <div class="card">
      <div class="card-title"><span class="title-bar"></span>日志偏好</div>
      <label class="pref-row">
        <input type="checkbox" v-model="autoScroll" @change="saveAutoScroll" />
        <span>工具调用日志自动滚动到底部（任务运行页 / 任务监控）</span>
      </label>
    </div>

    <div class="card">
      <div class="card-title"><span class="title-bar"></span>演示模式</div>
      <label class="pref-row">
        <input type="checkbox" :checked="demoMode" @change="toggleDemo" />
        <span>开启演示模式：在首页 / 任务运行 / 报告 / 知识库页面显示轻量讲解气泡（答辩加分项）</span>
      </label>
    </div>

    <div class="card">
      <div class="card-title"><span class="title-bar"></span>帮助与引导</div>
      <p class="text-sub">重新查看新手引导与页内提示，或前往帮助中心了解更多。</p>
      <div class="data-actions">
        <button class="btn btn-secondary" @click="replayTour">重播新手引导</button>
        <button class="btn btn-secondary" @click="resetHints">重置全部提示</button>
        <router-link to="/help" class="btn btn-secondary">打开帮助中心</router-link>
      </div>
    </div>

    <div class="card">
      <div class="card-title"><span class="title-bar"></span>本地数据</div>
      <div class="data-actions">
        <button class="btn btn-secondary" @click="clearNotif">清空通知中心</button>
        <button class="btn btn-secondary" @click="clearTemplates">清空自定义任务模板</button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { IDENTITIES, currentIdentity, setIdentity } from '../composables/useIdentity'
import { useToast } from '../composables/useToast'
import AppIcon from '../components/AppIcon.vue'
import api from '../api'
import { customTemplates, removeTemplate } from '../composables/useTemplates'
import { setBreadcrumb } from '../composables/useBreadcrumb'
import { demoMode, setDemoMode } from '../composables/useDemoMode'
import {
  theme, density, defaultKbTags, setTheme, setDensity, setDefaultKbTags,
} from '../composables/usePreferences'
import { resetOnboarding } from '../composables/useOnboarding'
import { useHints } from '../composables/useHints'

const toast = useToast()
const AUTO_KEY = 'codelens_log_autoscroll'
const autoScroll = ref(true)
const kbTagsInput = ref(defaultKbTags.value.join(','))
const hints = useHints()
function replayTour() { resetOnboarding(); toast.success('新手引导已重新开启') }
function resetHints() { hints.resetAll(); toast.success('已重置全部页内提示') }

onMounted(() => {
  setBreadcrumb([{ label: '首页', to: '/' }, { label: '个人设置' }])
  try {
    autoScroll.value = localStorage.getItem(AUTO_KEY) !== '0'
  } catch {
    autoScroll.value = true
  }
})

function chooseIdentity(key) {
  setIdentity(key, true)
  toast.success('已设为默认身份：' + (IDENTITIES.find(i => i.key === key)?.label || key))
}

function chooseTheme(v) {
  setTheme(v)
  const label = { eye: '护眼模式', dark: '暗色模式', light: '浅色模式' }[v] || '浅色模式'
  toast.success('已切换为' + label)
}
function chooseDensity(v) {
  setDensity(v)
  toast.success(v === 'compact' ? '已切换为紧凑密度' : '已切换为标准密度')
}

function saveKbTags() {
  const arr = kbTagsInput.value.split(',').map(s => s.trim()).filter(Boolean)
  setDefaultKbTags(arr)
  toast.success(arr.length ? '默认知识库标签已保存' : '已清空默认知识库标签')
}

function saveAutoScroll() {
  try {
    localStorage.setItem(AUTO_KEY, autoScroll.value ? '1' : '0')
  } catch {
    /* ignore */
  }
  toast.success('日志滚动偏好已保存')
}

function toggleDemo(e) {
  setDemoMode(e.target.checked)
  toast.success(e.target.checked ? '演示模式已开启' : '演示模式已关闭')
}

async function clearNotif() {
  try {
    await api.clearNotificationsApi()

    toast.success('通知中心已清空')
  } catch {
    toast.error('清空通知失败')
  }
}

function clearTemplates() {
  if (!customTemplates.length) { toast.info('暂无自定义模板'); return }
  const ids = customTemplates.map(t => t.id)
  ids.forEach(id => removeTemplate(id))
  toast.success('已清空自定义任务模板')
}
</script>

<style scoped>
.settings-page { display: flex; flex-direction: column; gap: var(--section-gap); }
.id-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: var(--inner-gap);
}
.id-card {
  width: 100%;
  text-align: left;
  font: inherit;
  color: inherit;
  border: 2px solid var(--border);
  border-radius: var(--radius);
  padding: 16px;
  cursor: pointer;
  transition: all 0.18s ease;
  position: relative;
  background: var(--card-bg);
}
.id-card:hover { border-color: var(--primary); background: var(--primary-soft); }
.id-card.active { border-color: var(--primary); background: var(--primary-soft); }
.id-ic { font-size: 26px; }
.id-label { font-size: 14px; font-weight: 600; color: var(--text-primary); margin-top: 8px; }
.id-check { font-size: 12px; color: var(--primary); font-weight: 600; margin-top: 8px; }
.pref-row { display: flex; align-items: center; gap: 10px; font-size: 14px; color: var(--text-primary); cursor: pointer; }
.pref-row input { width: auto; }
.data-actions { display: flex; gap: 12px; flex-wrap: wrap; }

/* 外观偏好分段控件 */
.pref-block { display: flex; align-items: center; gap: 14px; margin-top: 12px; flex-wrap: wrap; }
.pref-block:first-of-type { margin-top: 4px; }
.pref-label { font-size: 13px; color: var(--text-secondary); min-width: 72px; }
.seg {
  display: inline-flex;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  overflow: hidden;
}
.seg-btn {
  border: none;
  background: var(--card-bg);
  color: var(--text-secondary);
  padding: 7px 16px;
  font-size: 13px;
  cursor: pointer;
  transition: all 0.18s ease;
}
.seg-btn + .seg-btn { border-left: 1px solid var(--border); }
.seg-btn:hover { background: var(--primary-soft); color: var(--primary); }
.seg-btn.active { background: var(--primary); color: #fff; font-weight: 600; }

.kb-tags-row { display: flex; gap: 10px; margin-top: 12px; flex-wrap: wrap; }
.kb-tags-row input { flex: 1; min-width: 220px; }
</style>