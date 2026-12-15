<!-- 404 页面不存在 -->
<template>
  <div class="nf-wrap">
    <div class="nf-code">404</div>
    <div class="nf-title">页面走丢了</div>
    <div class="nf-desc">你访问的页面不存在，或链接已失效</div>
    <div class="nf-actions">
      <router-link to="/" class="btn btn-primary">返回工作台</router-link>
      <button class="btn btn-secondary" @click="$router.back()">返回上一页</button>
    </div>
  </div>
</template>

<script setup>
import { onMounted } from 'vue'
import { setBreadcrumb } from '../composables/useBreadcrumb'

onMounted(() => setBreadcrumb([{ label: '首页', to: '/' }, { label: '404 页面不存在' }]))
</script>

<style scoped>
.nf-wrap { text-align: center; padding: 72px 20px; }
.nf-code { font-size: 88px; font-weight: 800; color: var(--primary-light); line-height: 1; }
.nf-title { font-size: 20px; font-weight: 600; color: var(--text-primary); margin-top: 12px; }
.nf-desc { font-size: 14px; color: var(--text-secondary); margin-top: 8px; }
.nf-actions { display: flex; gap: 12px; justify-content: center; margin-top: 24px; }
</style>