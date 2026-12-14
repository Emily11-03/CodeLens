<!-- 生成来源标识徽标（P1-03 / N-03 单一数据源）
  - 来源由生成引擎/接口返回的 _source 字段驱动，禁止父组件硬编码 variant，杜绝“来源错配”矛盾。
  - source 取值：
    local-rule   本地规则引擎生成 · 非模型推理（黄色警示）
    backend-task 后端专项任务流水线（真实平台模式，蓝色提示）
    degrade      后端专项任务流水线（演示默认降级模拟模式，蓝色提示）
  - 兼容旧用法：仅传 variant（local|backend）时按传统文案展示。
-->
<template>
  <div class="gen-source-badge" :class="`gen-source-${meta.variant}`">
    <span class="gen-source-icon"><AppIcon :name="meta.icon" :size="15" /></span>
    <span class="gen-source-text">{{ text || meta.text }}</span>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { SOURCE_META } from '../config/capabilities'
import AppIcon from './AppIcon.vue'

const props = defineProps({
  source: { type: String, default: '' },   // local-rule | backend-task | degrade（推荐）
  variant: { type: String, default: '' },  // local | backend（旧用法兼容）
  text: { type: String, default: '' },
})

const meta = computed(() => {
  if (props.source && SOURCE_META[props.source]) return SOURCE_META[props.source]
  if (props.variant === 'backend') return SOURCE_META['backend-task']
  return SOURCE_META['local-rule']
})
</script>

<style scoped>
.gen-source-badge {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 14px;
  border-radius: var(--radius-sm);
  font-size: 12.5px;
  font-weight: 500;
  margin-bottom: 16px;
  border: 1px solid transparent;
}
.gen-source-local {
  background: var(--warn-bg);
  border-color: var(--warn);
  color: var(--warn);
}
.gen-source-backend {
  background: var(--primary-soft);
  border-color: var(--primary-light);
  color: var(--primary);
}
.gen-source-icon { font-size: 15px; }
</style>