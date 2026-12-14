<!-- 代码思维流程可视化组件：以图片形式呈现思维流程
  将步骤渲染为纵向流程图，并自动/手动导出 PNG 图片，满足「主要以图片格式呈现」的要求。
  约束：纯前端 SVG/DOM + html-to-image 导出，不涉及后端。
-->
<template>
  <div class="mind-flow">
    <div class="mf-toolbar">
      <span class="mf-hint">🧭 思维流程可视化（图片形式呈现）</span>
      <button class="btn btn-primary btn-sm" :class="{ 'is-loading': exporting }" :disabled="exporting" @click="exportPng">
        <span v-if="exporting" class="btn-spinner"></span>{{ exporting ? '导出中…' : '⬇ 导出 PNG 图片' }}
      </button>
    </div>

    <!-- 截图源（生成图片后隐藏，仅用于再次导出） -->
    <div ref="chartRef" class="mf-canvas" :style="{ position: imgSrc ? 'absolute' : 'relative', left: imgSrc ? '-99999px' : '0', opacity: imgSrc ? 0 : 1 }">
      <div class="mf-title">{{ title }}</div>
      <div class="mf-steps">
        <div v-for="(s, i) in steps" :key="i" class="mf-step">
          <div class="mf-node">
            <span class="mf-idx">{{ i + 1 }}</span>
            <div class="mf-body">
              <div class="mf-step-title">{{ s.title }}</div>
              <div v-if="s.desc" class="mf-step-desc">{{ s.desc }}</div>
            </div>
          </div>
          <div v-if="i < steps.length - 1" class="mf-arrow">↓</div>
        </div>
      </div>
      <div class="mf-footer">CodeLens · 代码思维流程笔记 · 仅供学习参考</div>
    </div>

    <!-- 图片预览（图片格式呈现） -->
    <div v-if="imgSrc" class="mf-preview">
      <div class="mf-preview-label">图片预览（可右键另存为图片）</div>
      <img :src="imgSrc" class="mf-img" alt="代码思维流程图" />
    </div>
    <div v-else-if="!steps.length" class="mf-empty">暂无思维流程步骤</div>
  </div>
</template>

<script setup>
import { ref, watch, onMounted, nextTick } from 'vue'
import { toPng } from 'html-to-image'
import { useToast } from '../composables/useToast'
import { downloadDataUrl } from '../utils/download'

const props = defineProps({
  steps: { type: Array, default: () => [] },
  title: { type: String, default: '代码思维流程笔记' },
})
const toast = useToast()
const chartRef = ref(null)
const imgSrc = ref('')
const exporting = ref(false)

async function capture() {
  if (!chartRef.value || !props.steps.length) { imgSrc.value = ''; return }
  await nextTick()
  try {
    imgSrc.value = await toPng(chartRef.value, { pixelRatio: 2, backgroundColor: '#ffffff' })
  } catch {
    imgSrc.value = ''
  }
}

watch(() => props.steps, capture, { deep: true })
onMounted(capture)

async function exportPng() {
  if (!props.steps.length) { toast.warning('暂无可导出的流程图'); return }
  exporting.value = true
  try {
    const url = imgSrc.value || (chartRef.value && await toPng(chartRef.value, { pixelRatio: 2, backgroundColor: '#ffffff' }))
    if (!url) throw new Error('生成图片失败')
    downloadDataUrl('代码思维流程图_' + Date.now() + '.png', url)
    toast.success('已导出思维流程图片（PNG）')
  } catch (e) {
    toast.error('导出图片失败，请重试')
  } finally {
    exporting.value = false
  }
}
</script>

<style scoped>
.mind-flow { display: flex; flex-direction: column; gap: 12px; }
.mf-toolbar { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; }
.mf-hint { font-size: 13px; color: var(--text-secondary); }
.mf-canvas {
  background: #ffffff; border: 1px solid var(--border); border-radius: var(--radius-sm);
  padding: 24px; max-width: 720px;
}
.mf-title { text-align: center; font-size: 17px; font-weight: 700; color: #0F7166; margin-bottom: 18px; }
.mf-steps { display: flex; flex-direction: column; align-items: stretch; }
.mf-step { display: flex; flex-direction: column; align-items: center; }
.mf-node {
  display: flex; align-items: flex-start; gap: 12px; width: 100%;
  border: 1.5px solid #0F7166; border-radius: 10px; padding: 12px 16px; background: #F2F9F7;
}
.mf-idx {
  flex: 0 0 auto; width: 26px; height: 26px; border-radius: 50%;
  background: #0F7166; color: #fff; font-size: 14px; font-weight: 700;
  display: flex; align-items: center; justify-content: center;
}
.mf-body { flex: 1; }
.mf-step-title { font-size: 14px; font-weight: 600; color: #123; line-height: 1.5; }
.mf-step-desc { font-size: 12.5px; color: #556; margin-top: 4px; line-height: 1.6; white-space: pre-wrap; }
.mf-arrow { color: #0F7166; font-size: 20px; line-height: 1; margin: 4px 0; }
.mf-footer { text-align: center; color: #99a; font-size: 11px; margin-top: 18px; }
.mf-preview { display: flex; flex-direction: column; gap: 6px; }
.mf-preview-label { font-size: 12px; color: var(--text-secondary); }
.mf-img { max-width: 100%; border: 1px solid var(--border); border-radius: var(--radius-sm); }
.mf-empty { color: var(--text-secondary); font-size: 13px; padding: 20px; text-align: center; }
</style>