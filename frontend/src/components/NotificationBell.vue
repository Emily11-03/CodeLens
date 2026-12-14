<!-- 右上角通知铃铛：任务完成/失败等事件生成通知，支持已读标记 -->
<template>
  <div class="bell-wrap" ref="wrapRef">
    <button class="bell-btn" title="通知中心" @click="open = !open">
      <span class="bell-ico"><AppIcon name="bell" :size="17" /></span>
      <span v-if="unreadCount" class="bell-badge">{{ unreadCount > 99 ? '99+' : unreadCount }}</span>
    </button>
    <transition name="drop">
      <div v-if="open" class="bell-panel">
        <div class="bell-head">
          <span class="bell-title">通知</span>
          <div class="bell-head-actions">
            <select v-model="levelFilter" class="bell-filter" aria-label="按级别筛选通知" @change="load">
              <option value="">全部级别</option>
              <option value="success">成功</option>
              <option value="warning">警告</option>
              <option value="error">错误</option>
              <option value="info">信息</option>
            </select>
            <button class="link-btn" @click="markAllRead">全部已读</button>
            <button class="link-btn" @click="clearAll">清空</button>
          </div>
        </div>
        <div v-if="items.length === 0" class="bell-empty">暂无通知</div>
        <div v-else class="bell-list">
          <div
            v-for="n in sortedNotifications"
            :key="n.id"
            class="bell-item"
            :class="{ unread: !n.read }"
            role="button"
            tabindex="0"
            @click="onClick(n)"
            @keydown.enter="onClick(n)"
          >
            <span class="bell-dot" :class="'dot-' + n.level"></span>
            <div class="bell-body">
              <div class="bell-item-title">{{ n.title }}</div>
              <div v-if="n.desc" class="bell-item-desc">{{ n.desc }}</div>
              <div class="bell-time">{{ fmt(n.time) }}</div>
            </div>
            <button class="bell-del" @click.stop="removeNotification(n.id)">×</button>
          </div>
        </div>
      </div>
    </transition>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import { useRouter } from 'vue-router'
import api from '../api'
import AppIcon from './AppIcon.vue'
import { usePolling } from '../composables/usePolling'

const router = useRouter()
const open = ref(false)
const wrapRef = ref(null)
const items = ref([])
// N-02：按级别筛选通知（空字符串=全部）
const levelFilter = ref('')

// N-5：统一轮询（页面隐藏时自动跳过）
const poll = usePolling(load, 15000)

// 服务端通知（P1-6）：按时间倒序展示，未读计数由后端数据派生
const sortedNotifications = computed(() => [...items.value].sort((a, b) => new Date(b.time) - new Date(a.time)))
const unreadCount = computed(() => items.value.filter(n => !n.read).length)

function fmt(ts) {
  if (!ts) return ''
  const d = new Date(ts)
  const p = n => String(n).padStart(2, '0')
  return `${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`
}

async function load() {
  try {
    const params = levelFilter.value ? { level: levelFilter.value } : undefined
    const r = await api.listNotifications(params)
    items.value = r.items || []
  } catch { /* 忽略 */ }
}
async function markAllRead() {
  try { await api.readAllNotifications(); items.value.forEach(n => { n.read = true }) } catch { /* ignore */ }
}
async function clearAll() {
  try { await api.clearNotificationsApi(); items.value = [] } catch { /* ignore */ }
}
async function onClick(n) {
  try { if (!n.read) { await api.readNotification(n.id); n.read = true } } catch { /* ignore */ }
  open.value = false
  if (n.task_id) router.push(`/tasks/${n.task_id}/run`)
}
async function removeNotification(id) {
  // P2-01：调用后端删除单条通知后再本地移除，刷新/轮询后不再复活
  try {
    await api.deleteNotification(id)
    items.value = items.value.filter(n => n.id !== id)
  } catch { /* 删除失败保留原状 */ }
}
function onDocClick(e) { if (wrapRef.value && !wrapRef.value.contains(e.target)) open.value = false }

onMounted(() => { load(); poll.start(); document.addEventListener('click', onDocClick) })
onBeforeUnmount(() => { document.removeEventListener('click', onDocClick) })
</script>

<style scoped>
.bell-wrap { position: relative; }
.bell-btn {
  position: relative;
  width: 38px;
  height: 38px;
  border-radius: 50%;
  border: 1px solid var(--border);
  background: var(--card-bg);
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.2s ease;
}
.bell-btn:hover { background: var(--primary-soft); border-color: var(--primary-light); }
.bell-ico { font-size: 16px; }
.bell-badge {
  position: absolute;
  top: -4px;
  right: -4px;
  min-width: 17px;
  height: 17px;
  padding: 0 4px;
  border-radius: 9px;
  background: var(--danger);
  color: #fff;
  font-size: 10px;
  font-weight: 600;
  display: flex;
  align-items: center;
  justify-content: center;
}
.bell-panel {
  position: absolute;
  top: 46px;
  right: 0;
  width: 340px;
  max-width: 86vw;
  background: var(--card-bg);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  box-shadow: var(--shadow-md);
  z-index: 1500;
  overflow: hidden;
}
.bell-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 14px;
  border-bottom: 1px solid var(--border-soft);
}
.bell-title { font-size: 14px; font-weight: 600; color: var(--text-primary); }
.bell-head-actions { display: flex; gap: 10px; align-items: center; }
.bell-filter {
  font-size: 12px; padding: 2px 6px; border: 1px solid var(--border);
  border-radius: 6px; background: var(--card-bg); color: var(--text-primary); cursor: pointer;
}
.link-btn {
  background: none;
  border: none;
  color: var(--primary);
  font-size: 12px;
  cursor: pointer;
  padding: 0;
}
.link-btn:hover { text-decoration: underline; }
.bell-empty { padding: 28px; text-align: center; font-size: 13px; color: var(--text-secondary); }
.bell-list { max-height: 360px; overflow-y: auto; }
.bell-item {
  display: flex;
  gap: 10px;
  padding: 12px 14px;
  border-bottom: 1px solid var(--border-soft);
  cursor: pointer;
  align-items: flex-start;
}
.bell-item:hover { background: var(--primary-soft); }
.bell-item.unread { background: var(--primary-soft); }
.bell-dot { width: 8px; height: 8px; border-radius: 50%; margin-top: 5px; flex-shrink: 0; background: var(--text-faint); }
.dot-success { background: var(--success); }
.dot-warning { background: var(--warning); }
.dot-error { background: var(--danger); }
.dot-info { background: var(--primary); }
.bell-body { flex: 1; min-width: 0; }
.bell-item-title { font-size: 13px; color: var(--text-primary); font-weight: 500; }
.bell-item-desc { font-size: 12px; color: var(--text-secondary); margin-top: 2px; }
.bell-time { font-size: 11px; color: var(--text-faint); margin-top: 4px; }
.bell-del {
  background: none;
  border: none;
  color: var(--text-faint);
  cursor: pointer;
  font-size: 15px;
  line-height: 1;
}
.drop-enter-active, .drop-leave-active { transition: all 0.18s ease; }
.drop-enter-from, .drop-leave-to { opacity: 0; transform: translateY(-6px); }
</style>