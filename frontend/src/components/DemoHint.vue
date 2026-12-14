<!-- 演示模式轻量气泡：仅在「个人设置 → 演示模式」开启时显示，可关闭 -->
<template>
  <transition name="dh">
    <div v-if="demoMode && visible" class="demo-hint">
      <span class="dh-badge">演示提示</span>
      <span class="dh-text"><slot>{{ text }}</slot></span>
      <button class="dh-close" title="关闭提示" @click="visible = false">×</button>
    </div>
  </transition>
</template>

<script setup>
import { ref } from 'vue'
import { demoMode } from '../composables/useDemoMode'

defineProps({ text: { type: String, default: '' } })
const visible = ref(true)
</script>

<style scoped>
.demo-hint {
  position: fixed;
  right: 24px;
  top: 84px;
  z-index: 60;
  display: flex;
  align-items: flex-start;
  gap: 8px;
  max-width: 280px;
  padding: 10px 12px;
  background: var(--primary-soft);
  border: 1px solid var(--primary-light);
  border-radius: var(--radius);
  box-shadow: var(--shadow);
  font-size: 12px;
  color: var(--text-primary);
  line-height: 1.6;
}
.dh-badge {
  flex-shrink: 0;
  font-size: 11px;
  font-weight: 600;
  color: var(--primary);
  background: var(--primary-light);
  border-radius: 8px;
  padding: 2px 8px;
}
.dh-text { flex: 1; }
.dh-close {
  background: none;
  border: none;
  cursor: pointer;
  color: var(--text-secondary);
  font-size: 15px;
  line-height: 1;
}
.dh-enter-active, .dh-leave-active { transition: all 0.2s ease; }
.dh-enter-from, .dh-leave-to { opacity: 0; transform: translateY(-6px); }
@media (max-width: 768px) {
  .demo-hint { right: 12px; left: 12px; top: auto; bottom: 76px; max-width: none; }
}
</style>