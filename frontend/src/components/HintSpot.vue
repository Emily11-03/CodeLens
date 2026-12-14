<!-- 行内上下文提示气泡（v3.0 4.3-2）
  - 带 i 图标的一行提示；点击「知道了」关闭并写入 localStorage（同 key 不再出现）。
  - 用法：<HintSpot hint-key="report:evidence" text="核验通过 = ..." />
-->
<template>
  <transition name="hint-fade">
    <div v-if="show" class="hint-spot" role="note">
      <span class="hint-i" aria-hidden="true">i</span>
      <p class="hint-text">{{ text }}</p>
      <button class="hint-close" @click="dismiss">知道了</button>
    </div>
  </transition>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useHints } from '../composables/useHints'

const props = defineProps({
  hintKey: { type: String, required: true },
  text: { type: String, required: true },
  persist: { type: Boolean, default: true }, // false 则仅本会话隐藏
})
const hints = useHints()
const show = ref(false)

onMounted(() => {
  show.value = !(props.persist && hints.isDismissed(props.hintKey))
})

function dismiss() {
  show.value = false
  if (props.persist) hints.dismiss(props.hintKey)
}
</script>

<style scoped>
.hint-spot {
  display: flex; align-items: flex-start; gap: 10px;
  padding: 10px 14px;
  background: var(--info);
  border: 1px solid var(--primary-light);
  border-radius: var(--radius-sm);
  color: var(--info-text);
  font-size: 13px;
  line-height: 1.6;
}
.hint-i {
  flex-shrink: 0;
  width: 18px; height: 18px; border-radius: 50%;
  background: var(--primary); color: #fff;
  font-size: 12px; font-style: italic; font-weight: 700;
  display: flex; align-items: center; justify-content: center;
  margin-top: 1px;
}
.hint-text { flex: 1; }
.hint-close {
  flex-shrink: 0;
  background: transparent; border: none; cursor: pointer;
  color: var(--primary); font-size: 12px; font-weight: 600;
  padding: 2px 4px;
}
.hint-close:hover { text-decoration: underline; }
.hint-fade-enter-active, .hint-fade-leave-active { transition: opacity var(--dur-2) var(--ease); }
.hint-fade-enter-from, .hint-fade-leave-to { opacity: 0; }
</style>