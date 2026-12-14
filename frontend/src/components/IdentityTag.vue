<!-- 顶部导航常驻身份标签（任务1）
  约束：
  - 显示当前身份；点击重新唤起身份选择弹窗
  - 切换身份只改前端视图，不动业务数据
-->
<template>
  <button v-if="identity" class="identity-tag" @click="$emit('switch')">
    <span class="it-icon"><AppIcon :name="identity.svg || 'info'" :size="15" /></span>
    <span class="it-label">{{ identity.label }}</span>
    <span class="it-switch">切换</span>
  </button>
  <button v-else class="identity-tag unselected" @click="$emit('switch')">
    <span class="it-icon">？</span>
    <span class="it-label">未选择身份</span>
    <span class="it-switch">选择</span>
  </button>
</template>

<script setup>
import { computed } from 'vue'
import AppIcon from './AppIcon.vue'
import { currentIdentity } from '../composables/useIdentity'

defineEmits(['switch'])

const identity = computed(() => currentIdentity.value)
</script>

<style scoped>
.identity-tag {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 6px 12px;
  border-radius: 20px;
  background: var(--primary-soft);
  color: var(--primary);
  border: 1px solid var(--primary-light);
  cursor: pointer;
  font-size: 12.5px;
  font-weight: 600;
  transition: all 0.15s ease;
}
.identity-tag:hover {
  background: var(--primary-light);
}
.identity-tag.unselected {
  background: var(--border-soft);
  color: var(--text-sub);
  border-color: var(--border);
}
.it-icon {
  font-size: 15px;
}
.it-switch {
  font-size: 11px;
  opacity: 0.7;
  padding-left: 6px;
  border-left: 1px solid currentColor;
  margin-left: 2px;
}
</style>