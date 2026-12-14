<!-- 证据引用展示组件（P1 五页复用）
  - 展示引用证据：文件路径 + 行号 + evidence_id
  - 核验通过/待确认标签、一键复制、跳转报告页查看证据
  - 待确认项提示人工复核
-->
<template>
  <div class="ev-list">
    <div v-if="!evidenceRefs || evidenceRefs.length === 0" class="text-faint">无证据引用</div>
    <div
      v-for="(e, i) in evidenceRefs"
      :key="e.evidence_id || i"
      class="ev-item"
      :class="{ pending: e.pending }"
    >
      <div class="ev-line">
        <code class="ev-loc">{{ e.file_path }}:{{ e.line_start }}-{{ e.line_end }}</code>
        <!-- P1-5：区分「本地规则提取（未经核验）」与「后端脚本核验通过/失败」 -->
        <span v-if="e.source === 'local-rule'" class="tag tag-muted">🔶 规则提取·未经核验</span>
        <span v-else class="tag" :class="e.check_passed ? 'tag-ok' : 'tag-warn'">
          {{ e.check_passed ? '✅ 核验通过' : '⚠️ 待确认' }}
        </span>
        <button class="btn btn-secondary btn-sm" @click="copy(e)">📋 复制</button>
        <router-link
          v-if="taskId"
          :to="`/tasks/${taskId}/report`"
          class="btn btn-ghost btn-sm"
        >查看报告证据</router-link>
        <span v-if="copiedId === e.evidence_id" class="tag tag-ok">已复制 ✓</span>
      </div>
      <div class="ev-meta">
        <span class="text-sub">evidence_id：</span><code class="ev-id">{{ e.evidence_id }}</code>
        <span v-if="e.purpose" class="text-faint ev-purpose"> · {{ e.purpose }}</span>
        <span v-if="e.check_reason" class="text-faint ev-purpose"> · {{ e.check_reason }}</span>
      </div>
      <div v-if="e.pending" class="ev-pending-tip">
        该引用未通过独立脚本核验，请人工复核原始材料【evidence_id：{{ e.evidence_id }}】
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useToast } from '../composables/useToast'

const props = defineProps({
  evidenceRefs: { type: Array, default: () => [] },
  taskId: { type: String, default: '' },
})

const toast = useToast()
const copiedId = ref(null)

async function copy(e) {
  const text = `${e.file_path}:${e.line_start}-${e.line_end}  evidence_id=${e.evidence_id}`
  try {
    await navigator.clipboard.writeText(text)
    toast.success('已复制证据定位')
  } catch {
    toast.info(text)
  }
  copiedId.value = e.evidence_id
  setTimeout(() => { if (copiedId.value === e.evidence_id) copiedId.value = null }, 2000)
}
</script>

<style scoped>
.ev-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.ev-item {
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 12px;
  background: var(--card-bg);
}
.ev-item.pending {
  border-color: var(--warn);
  background: var(--assumption-bg);
}
.ev-line {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}
.ev-loc {
  font-family: ui-monospace, Consolas, monospace;
  font-size: 12px;
  color: var(--text-primary);
  word-break: break-all;
}
.ev-meta {
  margin-top: 6px;
  font-size: 12px;
}
.ev-id {
  font-family: ui-monospace, Consolas, monospace;
  font-size: 11.5px;
  color: var(--text-secondary);
  word-break: break-all;
}
.ev-purpose {
  font-size: 12px;
}
.ev-pending-tip {
  margin-top: 8px;
  padding: 8px 12px;
  background: var(--warn-bg);
  border-left: 3px solid var(--warn);
  border-radius: 4px;
  font-size: 12.5px;
  color: var(--warn);
}
</style>