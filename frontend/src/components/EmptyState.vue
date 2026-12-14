<!-- 统一空状态组件（v3.0 4.3-4 增强版）
  - 向后兼容旧用法：icon / title / desc / actionText / actionTo / @action
  - 新增：kind（empty|no-result|error|loading）、action 对象、secondary 次行动、illustration SVG 插画
  - 四种语义区分：空列表 / 搜索无结果 / 错误 / 加载中
-->
<template>
  <div class="empty-box" :class="`empty-${kind}`">
    <div v-if="illustration" class="empty-illus" v-html="illustration" aria-hidden="true"></div>
    <div v-else class="empty-icon" aria-hidden="true">{{ icon }}</div>
    <div class="empty-title">{{ title }}</div>
    <div v-if="desc" class="empty-desc">{{ desc }}</div>
    <div v-if="hasAction" class="empty-action">
      <router-link v-if="actionTo && !action" :to="actionTo" class="btn btn-primary btn-sm">{{ actionText }}</router-link>
      <button v-else-if="action" class="btn btn-primary btn-sm" @click="onPrimary">{{ action.label }}</button>
      <button v-else class="btn btn-primary btn-sm" @click="$emit('action')">{{ actionText }}</button>
      <button v-if="secondary" class="btn btn-ghost btn-sm" @click="secondary.onClick">{{ secondary.label }}</button>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'

const props = defineProps({
  icon: { type: String, default: '📭' },
  title: { type: String, default: '暂无数据' },
  desc: { type: String, default: '' },
  actionText: { type: String, default: '' },
  actionTo: { type: String, default: '' },
  // v3.0 增强
  kind: { type: String, default: 'empty' }, // empty | no-result | error | loading
  action: { type: Object, default: null },   // { label, to?, onClick? }
  secondary: { type: Object, default: null }, // { label, onClick }
  illustration: { type: String, default: '' },
})
const emit = defineEmits(['action'])
const router = useRouter()

const hasAction = computed(() => !!props.actionText || !!props.action || !!props.secondary)

function onPrimary() {
  if (props.action.onClick) props.action.onClick()
  else if (props.action.to) router.push(props.action.to)
}
</script>

<style scoped>
.empty-box { text-align: center; padding: 40px 20px; }
.empty-icon { font-size: 40px; opacity: 0.55; line-height: 1; }
.empty-illus { display: flex; justify-content: center; margin-bottom: 8px; }
.empty-illus :deep(svg) { width: 88px; height: 88px; opacity: 0.9; }
.empty-title { font-size: 15px; font-weight: 600; color: var(--text-primary); margin-top: 12px; }
.empty-desc { font-size: 13px; color: var(--text-secondary); margin-top: 6px; line-height: 1.6; }
.empty-action { margin-top: 16px; display: flex; gap: 10px; justify-content: center; flex-wrap: wrap; }
/* 语义微调 */
.empty-error .empty-title { color: var(--danger-strong); }
.empty-no-result .empty-icon { opacity: 0.4; }
.empty-loading .empty-icon { animation: btn-spin 1s linear infinite; }
</style>