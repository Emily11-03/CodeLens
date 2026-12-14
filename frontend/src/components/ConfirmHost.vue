<!-- 全局二次确认弹窗（A-05 语义化）：基于 BaseDialog，具备可访问对话框能力 -->
<template>
  <BaseDialog :visible="state.visible" :title="state.title" @close="cancel">
    <p v-if="state.message" class="cf-msg">{{ state.message }}</p>
    <template #footer>
      <button class="btn btn-secondary" @click="cancel">{{ state.cancelText }}</button>
      <button class="btn" :class="state.danger ? 'btn-danger' : 'btn-primary'" @click="ok">
        {{ state.confirmText }}
      </button>
    </template>
  </BaseDialog>
</template>

<script setup>
import BaseDialog from './BaseDialog.vue'
import { confirmState as state, resolveConfirm } from '../composables/useConfirm'

function ok() { resolveConfirm(true) }
function cancel() { resolveConfirm(false) }
</script>

<style scoped>
.cf-msg { font-size: 13px; color: var(--text-secondary); line-height: 1.6; }
</style>