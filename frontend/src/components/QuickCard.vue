<!-- 快捷操作卡片组件
  - 白底，hover 阴影加深 + 轻微上浮
  - 图标统一 24px，内部文字对齐规范
  - P1 五项已为真实业务页，与普通功能卡片视觉完全一致
-->
<template>
  <div class="quick-card" role="button" tabindex="0" @click="onClick" @keydown.enter="onClick" @keydown.space.prevent="onClick">
    <div class="qc-head">
      <span class="qc-icon"><AppIcon :name="icon" :size="22" /></span>
    </div>
    <div class="qc-title">{{ title }}</div>
    <div v-if="desc" class="qc-desc">{{ desc }}</div>
  </div>
</template>

<script setup>
import AppIcon from './AppIcon.vue'
const props = defineProps({
  icon: { type: String, default: '◈' },
  title: { type: String, default: '' },
  desc: { type: String, default: '' },
  to: { type: String, default: '' },
})
const emit = defineEmits(['click'])

function onClick() {
  emit('click', { to: props.to })
}
</script>

<style scoped>
.quick-card {
  background: var(--card-bg);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 18px;
  cursor: pointer;
  transition: transform 0.2s ease, box-shadow 0.2s ease, border-color 0.2s ease;
  display: flex;
  flex-direction: column;
  min-height: 140px;
}
.quick-card:hover {
  box-shadow: var(--shadow-hover);
  transform: translateY(-3px);
  border-color: var(--primary-light);
}
.qc-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}
.qc-icon {
  font-size: 24px;
  width: 24px;
  height: 24px;
  line-height: 24px;
  text-align: center;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}
.qc-title {
  font-size: 14px;
  font-weight: 500;
  color: var(--text-primary);
  margin-top: 12px;
  line-height: 1.5;
}
.qc-desc {
  font-size: 12px;
  color: var(--text-secondary);
  margin-top: 6px;
  line-height: 1.6;
}
</style>