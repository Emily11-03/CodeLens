<!-- 全局状态标签组件（UX 升级）
  颜色规范：queued 灰色 / running 主色 / partial_success 橙色 / succeeded 绿色 / failed·cancelled 红色
  未来规划标签固定浅黄色
-->
<template>
  <span class="tag status-tag" :class="tagClass">{{ text }}</span>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  status: { type: String, default: '' },
  // 可选：finding 数量，用于 succeeded 时区分"未发现问题/发现N项问题"
  findingCount: { type: Number, default: null },
  // 是否显示后缀文案（默认显示）
  showSuffix: { type: Boolean, default: true },
})

// 状态 → 颜色类映射（严格按 UX 规范）
const STATUS_META = {
  queued: { label: '排队中', cls: 'tag-muted' },          // 灰色
  running: { label: '运行中', cls: 'tag-primary' },       // 主色
  partial_success: { label: '部分成功', cls: 'tag-warn' }, // 橙色
  succeeded: { label: '成功', cls: 'tag-ok' },            // 绿色
  failed: { label: '运行失败', cls: 'tag-danger' },       // 红色
  cancelled: { label: '已取消', cls: 'tag-danger' },      // 红色
}

const tagClass = computed(() => STATUS_META[props.status]?.cls || 'tag-muted')

const text = computed(() => {
  const meta = STATUS_META[props.status]
  if (!meta) return props.status
  if (!props.showSuffix) return meta.label
  // succeeded 区分"未发现问题"与"发现N项问题"
  if (props.status === 'succeeded') {
    if (props.findingCount !== null && props.findingCount > 0) {
      return `成功 · 发现 ${props.findingCount} 项问题`
    }
    return '成功 · 未发现问题'
  }
  if (props.status === 'failed') return '失败 · 任务运行失败'
  if (props.status === 'partial_success') return '部分成功 · 存在待确认假设'
  return meta.label
})
</script>

<style scoped>
.status-tag {
  white-space: nowrap;
}
</style>