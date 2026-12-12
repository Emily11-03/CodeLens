<!-- 全局 Toast 容器：右下/右上浮层，四种类型统一风格 -->
<template>
  <teleport to="body">
    <div class="toast-host">
      <transition-group name="toast">
        <div
          v-for="t in toasts"
          :key="t.id"
          class="toast"
          :class="'toast-' + t.type"
          @click="remove(t.id)"
        >
          <span class="toast-icon"><AppIcon :name="icon(t.type)" :size="16" /></span>
          <span class="toast-msg">{{ t.message }}</span>
          <button class="toast-close" @click.stop="remove(t.id)">×</button>
        </div>
      </transition-group>
    </div>
  </teleport>
</template>

<script setup>
import { useToast } from '../composables/useToast'
import AppIcon from './AppIcon.vue'

const { toasts, remove } = useToast()
const ICONS = { success: 'check', warning: 'warning', error: 'error', info: 'info' }
function icon(t) { return ICONS[t] || 'info' }
</script>

<style scoped>
.toast-host {
  position: fixed;
  top: 76px;
  right: 20px;
  z-index: 3000;
  display: flex;
  flex-direction: column;
  gap: 10px;
  pointer-events: none;
}
.toast {
  pointer-events: auto;
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 260px;
  max-width: 420px;
  padding: 12px 14px;
  border-radius: var(--radius-sm);
  background: var(--card-bg);
  box-shadow: var(--shadow-md);
  border-left: 4px solid var(--primary);
  font-size: 13px;
  color: var(--text-primary);
  cursor: pointer;
}
.toast-success { border-left-color: var(--success); }
.toast-warning { border-left-color: var(--warning); }
.toast-error { border-left-color: var(--danger); }
.toast-info { border-left-color: var(--primary); }
.toast-msg { flex: 1; line-height: 1.5; word-break: break-word; }
.toast-close {
  background: none;
  border: none;
  font-size: 16px;
  color: var(--text-secondary);
  cursor: pointer;
  line-height: 1;
}
.toast-enter-active, .toast-leave-active { transition: all 0.25s ease; }
.toast-enter-from { opacity: 0; transform: translateX(30px); }
.toast-leave-to { opacity: 0; transform: translateX(30px); }
@media (max-width: 600px) {
  .toast-host { left: 12px; right: 12px; top: auto; bottom: 16px; }
  .toast { min-width: 0; max-width: none; }
}
</style>