<!-- 参考知识库标签选择器：从私有知识库聚合标签，供 P1 任务选择「标签范围」作为参考 -->
<template>
  <div class="kts">
    <label class="aux-text">参考知识库标签（可选）</label>
    <div class="kts-chips">
      <button
        v-for="t in tags"
        :key="t"
        type="button"
        class="kts-chip"
        :class="{ on: modelValue.includes(t) }"
        @click="toggle(t)"
      >#{{ t }}</button>
      <span v-if="!tags.length" class="text-faint">知识库暂无标签，可在「私有知识库管理」中为文档打标签</span>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import api from '../api'

const props = defineProps({
  modelValue: { type: Array, default: () => [] },
})
const emit = defineEmits(['update:modelValue'])

const tags = ref([])

function toggle(t) {
  const set = new Set(props.modelValue)
  if (set.has(t)) set.delete(t)
  else set.add(t)
  emit('update:modelValue', [...set])
}

onMounted(async () => {
  try {
    const r = await api.listKnowledge()
    const s = new Set()
    ;(r.items || []).forEach(d => (d.tags || []).forEach(x => s.add(x)))
    tags.value = [...s]
  } catch {
    // 忽略
  }
})
</script>

<style scoped>
.kts { display: flex; flex-direction: column; gap: 6px; min-width: 200px; }
.kts-chips { display: flex; flex-wrap: wrap; gap: 6px; }
.kts-chip {
  border: 1px solid var(--border);
  background: var(--card-bg);
  color: var(--text-secondary);
  border-radius: 12px;
  padding: 3px 10px;
  font-size: 12px;
  cursor: pointer;
  transition: all 0.15s ease;
}
.kts-chip:hover { border-color: var(--primary); color: var(--primary); }
.kts-chip.on { background: var(--primary-soft); border-color: var(--primary); color: var(--primary); font-weight: 600; }
</style>