// 身份选择全局机制（任务1）
//
// 约束：
// - 身份仅存储于浏览器 localStorage，后端完全无感
// - 切换身份只改变前端视图渲染，不删除/修改任何业务数据
// - 支持两种持久化：勾选"记住"写入 localStorage；不勾选仅本次会话生效（sessionStorage 兜底 + 内存）
//
// 三种身份：student（计算机专业学生）/ engineer（在职程序员）/ freelance（自由开发者）

import { ref, computed } from 'vue'

const STORAGE_KEY = 'codelens_identity'
const SESSION_KEY = 'codelens_identity_session'

// 身份枚举
export const IDENTITIES = [
  {
    key: 'student',
    label: '计算机专业学生',
    icon: '🎓',
    svg: 'graduation-cap',
    desc: '面向课程作业、课设、实验项目，侧重代码学习、知识点梳理、缺陷排查',
  },
  {
    key: 'engineer',
    label: '在职程序员',
    icon: '⚙️',
    svg: 'wrench',
    desc: '面向真实业务项目，侧重风险预判、需求拆解、会议纪要解析',
  },
  {
    key: 'freelance',
    label: '自由开发者',
    icon: '🧭',
    svg: 'compass',
    desc: '通用模式，全部功能入口平铺展示',
  },
]

// 内存态（不勾选"记住"时使用，刷新重置）
const sessionIdentity = ref(null)
// 是否已初始化（避免重复读取）
let initialized = false

// 读取持久化身份（优先 localStorage「记住」，其次 sessionStorage「本次会话」）
function readPersisted() {
  try {
    const local = localStorage.getItem(STORAGE_KEY)
    if (local) return local
  } catch {
    /* ignore */
  }
  try {
    return sessionStorage.getItem(SESSION_KEY) || null
  } catch {
    return null
  }
}

function writePersisted(key) {
  try {
    if (key) localStorage.setItem(STORAGE_KEY, key)
    else localStorage.removeItem(STORAGE_KEY)
  } catch {
    /* localStorage 不可用时静默降级 */
  }
}

// 写入本次会话身份（不勾选「记住」时使用，刷新后保留在本标签页会话内）
function writeSession(key) {
  try {
    if (key) sessionStorage.setItem(SESSION_KEY, key)
    else sessionStorage.removeItem(SESSION_KEY)
  } catch {
    /* sessionStorage 不可用时静默降级 */
  }
}

// 当前身份 key（响应式）
const currentIdentityKey = ref(null)

// 初始化：从 localStorage 读取
export function initIdentity() {
  if (initialized) return
  initialized = true
  const persisted = readPersisted()
  if (persisted && IDENTITIES.some(i => i.key === persisted)) {
    currentIdentityKey.value = persisted
  }
}

// 当前身份对象
export const currentIdentity = computed(() =>
  IDENTITIES.find(i => i.key === currentIdentityKey.value) || null
)

// 是否已选择身份
export const hasIdentity = computed(() => !!currentIdentityKey.value)

// 设置身份
//   persist: true  → 写入 localStorage（"记住我的选择"）
//   persist: false → 仅本次会话生效（内存态，刷新重置）
export function setIdentity(key, persist = false) {
  if (!IDENTITIES.some(i => i.key === key)) return
  currentIdentityKey.value = key
  sessionIdentity.value = key
  if (persist) {
    writePersisted(key)
    writeSession(null)
  } else {
    // 不勾选「记住」：写入本次会话（sessionStorage 兜底，刷新本标签页仍保留），清除长期持久化
    writeSession(key)
    writePersisted(null)
  }
}

// 清除身份（一般用不到，保留以便重置）
export function clearIdentity() {
  currentIdentityKey.value = null
  sessionIdentity.value = null
  writePersisted(null)
  writeSession(null)
}

// 组合式入口：返回响应式身份状态与操作
export function useIdentity() {
  initIdentity()
  return {
    IDENTITIES,
    currentIdentityKey,
    currentIdentity,
    hasIdentity,
    setIdentity,
    clearIdentity,
    initIdentity,
  }
}