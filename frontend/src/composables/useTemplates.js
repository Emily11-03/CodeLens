// 用户自定义任务模板（本地持久化）
// 持久化于 localStorage["codelens_task_templates"]
import { reactive } from 'vue'

const KEY = 'codelens_task_templates'

function load() {
  try {
    const raw = localStorage.getItem(KEY)
    const arr = raw ? JSON.parse(raw) : []
    return Array.isArray(arr) ? arr : []
  } catch {
    return []
  }
}

export const customTemplates = reactive(load())

function persist() {
  try { localStorage.setItem(KEY, JSON.stringify(customTemplates)) } catch { /* ignore */ }
}

export function addTemplate(goal) {
  const g = String(goal || '').trim()
  if (!g) return null
  if (customTemplates.some(t => t.goal === g)) return null
  const t = { id: String(Date.now()), goal: g, createdAt: Date.now() }
  customTemplates.unshift(t)
  if (customTemplates.length > 30) customTemplates.splice(30)
  persist()
  return t
}

export function removeTemplate(id) {
  const i = customTemplates.findIndex(t => t.id === id)
  if (i >= 0) { customTemplates.splice(i, 1); persist() }
}

// 编辑已有自定义模板（返回是否成功）
export function updateTemplate(id, goal) {
  const g = String(goal || '').trim()
  const t = customTemplates.find(x => x.id === id)
  if (!t || !g) return false
  t.goal = g
  persist()
  return true
}

export function useTemplates() {
  return { customTemplates, addTemplate, removeTemplate, updateTemplate }
}