<!-- 面包屑导航：items=[{label, to?}]，最后一项为当前页 -->
<template>
  <nav v-if="items && items.length" class="breadcrumb" aria-label="面包屑导航">
    <template v-for="(it, i) in items" :key="i">
      <router-link
        v-if="it.to && i < items.length - 1"
        :to="it.to"
        class="bc-link"
      >{{ it.label }}</router-link>
      <span v-else class="bc-current" :aria-current="i === items.length - 1 ? 'page' : undefined">
        {{ it.label }}
      </span>
      <span v-if="i < items.length - 1" class="bc-sep">›</span>
    </template>
  </nav>
</template>

<script setup>
defineProps({
  items: { type: Array, default: () => [] },
})
</script>

<style scoped>
.breadcrumb {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px;
  font-size: 13px;
  color: var(--text-secondary);
}
.bc-link {
  color: var(--text-secondary);
  text-decoration: none;
  transition: color 0.2s ease;
}
.bc-link:hover { color: var(--primary); text-decoration: underline; }
.bc-current { color: var(--text-primary); font-weight: 600; cursor: default; }
.bc-sep { color: var(--text-faint); margin: 0 2px; }
</style>