<!-- 身份选择弹窗（A-05 语义化）：基于 BaseDialog，具备 role="dialog"/aria-modal/焦点陷阱/Esc
  - 三个身份以 <button> 呈现（可 Tab 到达、可键盘确认）
  - 点击遮罩不关闭（closeOnMask=false），需明确选择或「暂不选择」
-->
<template>
  <BaseDialog :visible="visible" title="选择你的身份" :close-on-mask="false" @close="onCancel">
    <p class="im-sub">不同身份将展示差异化工作台视图，所有项目 / 任务 / 报告数据互通，可随时切换。</p>
    <div class="identity-cards">
      <button
        v-for="id in IDENTITIES"
        :key="id.key"
        type="button"
        class="identity-card"
        :class="{ selected: selectedKey === id.key }"
        @click="selectedKey = id.key"
      >
        <span class="ic-icon"><AppIcon :name="id.svg || 'info'" :size="24" /></span>
        <span class="ic-label">{{ id.label }}</span>
        <span class="ic-desc">{{ id.desc }}</span>
        <span v-if="selectedKey === id.key" class="ic-check"><AppIcon name="check" :size="14" /></span>
      </button>
    </div>
    <label class="remember-row">
      <input type="checkbox" v-model="remember" />
      <span>记住我的选择（写入浏览器本地存储，下次自动选中）</span>
    </label>
    <template #footer>
      <button class="btn btn-secondary" @click="onCancel">暂不选择</button>
      <button class="btn btn-primary" :disabled="!selectedKey" @click="onConfirm">确认进入工作台 →</button>
    </template>
  </BaseDialog>
</template>

<script setup>
import { ref, watch } from 'vue'
import { IDENTITIES, setIdentity } from '../composables/useIdentity'
import BaseDialog from './BaseDialog.vue'
import AppIcon from './AppIcon.vue'

const props = defineProps({ visible: { type: Boolean, default: false } })
const emit = defineEmits(['close', 'confirmed'])

const selectedKey = ref(null)
const remember = ref(false)

watch(() => props.visible, (v) => {
  if (v) { selectedKey.value = null; remember.value = false }
})

function onConfirm() {
  if (!selectedKey.value) return
  setIdentity(selectedKey.value, remember.value)
  emit('confirmed', selectedKey.value)
  emit('close')
}
function onCancel() { emit('close') }
</script>

<style scoped>
.im-sub { font-size: 12.5px; color: var(--text-sub); line-height: 1.6; }
.identity-cards { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin-top: 16px; }
@media (max-width: 620px) { .identity-cards { grid-template-columns: 1fr; } }
.identity-card {
  position: relative; text-align: left;
  border: 2px solid var(--border); border-radius: var(--radius);
  padding: 18px; cursor: pointer; background: var(--card);
  transition: all var(--dur-2) var(--ease);
  display: flex; flex-direction: column;
}
.identity-card:hover { border-color: var(--primary); background: var(--primary-soft); }
.identity-card.selected { border-color: var(--primary); background: var(--primary-soft); box-shadow: var(--shadow); }
.ic-icon { font-size: 28px; }
.ic-label { font-size: 14px; font-weight: 600; color: var(--text); margin-top: 8px; }
.ic-desc { font-size: 12px; color: var(--text-sub); margin-top: 6px; line-height: 1.5; }
.ic-check {
  position: absolute; top: 8px; right: 10px; width: 20px; height: 20px; border-radius: 50%;
  background: var(--primary); color: #fff; display: flex; align-items: center; justify-content: center;
}
.remember-row { display: flex; align-items: center; gap: 8px; margin-top: 18px; font-size: 13px; color: var(--text-sub); cursor: pointer; }
.remember-row input { width: auto; }
</style>