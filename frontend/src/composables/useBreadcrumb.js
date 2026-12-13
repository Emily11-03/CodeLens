// 全局面包屑状态：各页面 onMounted 时 setBreadcrumb([...])，App 统一渲染
import { ref } from 'vue'

export const breadcrumbItems = ref([])

export function setBreadcrumb(items) {
  breadcrumbItems.value = Array.isArray(items) ? items : []
}

export function clearBreadcrumb() {
  breadcrumbItems.value = []
}