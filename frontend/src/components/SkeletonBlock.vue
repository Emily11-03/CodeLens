<!-- 骨架屏组件：加载时占位，避免页面抖动
  variant: line | card | project-grid | task-list | detail
-->
<template>
  <div class="sk" aria-busy="true" aria-label="加载中">
    <template v-if="variant === 'project-grid'">
      <div class="sk-grid">
        <div v-for="i in count" :key="i" class="sk-proj">
          <div class="sk-line w50"></div>
          <div class="sk-line w70"></div>
          <div class="sk-block"></div>
          <div class="sk-line w40"></div>
        </div>
      </div>
    </template>

    <template v-else-if="variant === 'task-list'">
      <div class="sk-list">
        <div v-for="i in count" :key="i" class="sk-task">
          <div class="sk-line w40"></div>
          <div class="sk-line w80"></div>
          <div class="sk-line w30"></div>
        </div>
      </div>
    </template>

    <template v-else-if="variant === 'detail'">
      <div class="sk-panel">
        <div class="sk-line w40"></div>
        <div class="sk-block tall"></div>
        <div class="sk-line w90"></div>
        <div class="sk-line w70"></div>
      </div>
    </template>

    <template v-else>
      <div class="sk-panel">
        <div class="sk-line w30"></div>
        <div
          v-for="i in rows"
          :key="i"
          class="sk-line"
          :style="{ width: widths[i % widths.length] }"
        ></div>
      </div>
    </template>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  variant: { type: String, default: 'card' },
  rows: { type: Number, default: 3 },
  count: { type: Number, default: 3 },
})

const widths = computed(() => ['100%', '92%', '78%', '86%', '64%', '90%'])
</script>

<style scoped>
.sk { width: 100%; }
.sk-line, .sk-block, .sk-proj, .sk-task {
  background: linear-gradient(90deg, var(--skeleton-base) 25%, var(--skeleton-shine) 37%, var(--skeleton-base) 63%);
  background-size: 400% 100%;
  animation: sk-shine 1.4s ease infinite;
  border-radius: var(--radius-sm);
}
.sk-line { height: 12px; margin-bottom: 12px; }
.sk-line:last-child { margin-bottom: 0; }
.sk-block { height: 44px; margin: 8px 0 12px; border-radius: var(--radius-sm); }
.sk-block.tall { height: 140px; }
.w30 { width: 30%; } .w40 { width: 40%; } .w50 { width: 50%; }
.w60 { width: 60%; } .w70 { width: 70%; } .w80 { width: 80%; } .w90 { width: 90%; }
.sk-panel { padding: 4px 0; }
.sk-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: var(--section-gap); }
.sk-proj { height: 200px; padding: 18px; }
.sk-list { display: flex; flex-direction: column; gap: 12px; }
.sk-task { height: 104px; padding: 16px; }
@keyframes sk-shine {
  0% { background-position: 100% 50%; }
  100% { background-position: 0 50%; }
}
</style>