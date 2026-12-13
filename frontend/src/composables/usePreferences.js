// 个性化偏好：主题（浅色 / 护眼）、卡片密度（标准 / 紧凑）、默认知识库标签预设
// 全部持久化于 localStorage，仅影响前端展示，不影响业务数据
import { ref } from 'vue'

const THEME_KEY = 'codelens_theme'
const DENSITY_KEY = 'codelens_density'
const TAGS_KEY = 'codelens_default_kb_tags'

function readKey(key, fallback) {
  try {
    return localStorage.getItem(key) || fallback
  } catch {
    return fallback
  }
}

function parseTags(s) {
  return s ? String(s).split(',').map(x => x.trim()).filter(Boolean) : []
}

export const theme = ref(readKey(THEME_KEY, 'light'))       // light | eye | dark
export const density = ref(readKey(DENSITY_KEY, 'standard')) // standard | compact
export const defaultKbTags = ref(parseTags(readKey(TAGS_KEY, '')))

// 把偏好写入 <html> 的 data 属性，供 global.css 变量覆盖使用
function applyDom() {
  const el = document.documentElement
  el.setAttribute('data-theme', theme.value)
  el.setAttribute('data-density', density.value)
}

export function setTheme(v) {
  theme.value = ['eye', 'dark'].includes(v) ? v : 'light'
  try { localStorage.setItem(THEME_KEY, theme.value) } catch { /* ignore */ }
  applyDom()
}

export function setDensity(v) {
  density.value = v === 'compact' ? 'compact' : 'standard'
  try { localStorage.setItem(DENSITY_KEY, density.value) } catch { /* ignore */ }
  applyDom()
}

export function setDefaultKbTags(arr) {
  defaultKbTags.value = Array.isArray(arr) ? arr : []
  try { localStorage.setItem(TAGS_KEY, defaultKbTags.value.join(',')) } catch { /* ignore */ }
}

// 应用已存在的本地偏好（main.js 启动时调用）
export function applyStoredPreferences() {
  applyDom()
}

export function usePreferences() {
  return { theme, density, defaultKbTags, setTheme, setDensity, setDefaultKbTags }
}