// 三套差异化工作台配置 + 身份专属功能拖拽排序（持久化到 localStorage）
//
// v3.0（M-02/M-07）：引入 featureRegistry 作为「功能区单一元数据来源」（图标用 lucide 语义名），
// 导航 / 快捷卡 / 来源说明均从注册表派生，避免“新增功能需改四处、来源标注易错”。
//
// 导航结构：
//   ① commonNav   通用导航：全部身份常驻（项目列表 / 私有知识库管理 / 大模型提示词优化）——固定顺序，不可拖拽
//   ② identityNav 身份专属导航：按当前身份渲染，可在专属分组内拖拽排序
// 排序持久化：key = codelens:identity:<identityKey>:order（按身份隔离）

import { ref } from 'vue'

// ============ 功能区注册表（单一数据源）============
// source: backend=后端 Agent 任务；local=前端规则引擎；mixed=视路径而定
export const featureRegistry = {
  projects: { key: 'projects', label: '项目列表', icon: 'folder', to: '/', source: 'backend', group: 'common' },
  'knowledge-base': { key: 'knowledge-base', label: '私有知识库管理', icon: 'lock', to: '/knowledge-base', source: 'backend', group: 'common' },
  'prompt-optimize': { key: 'prompt-optimize', label: '大模型提示词优化', icon: 'sparkles', to: '/prompt-optimize', source: 'local', group: 'common' },
  'code-review': { key: 'code-review', label: '代码审查', icon: 'file-text', to: '/', source: 'backend', group: 'identity' },
  'mind-note': { key: 'mind-note', label: '代码思维流程笔记', icon: 'lightbulb', to: '/mind-note', source: 'backend', group: 'identity' },
  'exp-outline': { key: 'exp-outline', label: '实验文档知识提纲', icon: 'book-open', to: '/exp-outline', source: 'mixed', group: 'identity' },
  'courseware-assist': { key: 'courseware-assist', label: '课件辅助模块', icon: 'presentation', to: '/courseware-assist', source: 'local', group: 'identity' },
  'report-review': { key: 'report-review', label: '报告检阅模块', icon: 'search', to: '/report-review', source: 'local', group: 'identity' },
  'meeting-parse': { key: 'meeting-parse', label: '会议纪要解析', icon: 'clipboard-list', to: '/meeting-parse', source: 'backend', group: 'identity' },
  'risk-predict': { key: 'risk-predict', label: '项目风险预测分析', icon: 'shield-alert', to: '/risk-predict', source: 'backend', group: 'identity' },
  'srs-generate': { key: 'srs-generate', label: '业务需求提取分析（SRS 生成）', icon: 'file-text', to: '/srs-generate', source: 'local', group: 'identity' },
  'design-generate': { key: 'design-generate', label: '概要&详细设计生成', icon: 'puzzle', to: '/design-generate', source: 'local', group: 'identity' },
}
export function getFeature(key) { return featureRegistry[key] || null }
export function getFeatureSource(key) { return featureRegistry[key]?.source || 'local' }

// ① 通用导航（全部身份常驻，固定顺序，禁止拖拽）
export const commonNav = [
  { key: 'projects', icon: 'folder', label: '项目列表', to: '/' },
  { key: 'knowledge-base', icon: 'lock', label: '私有知识库管理', to: '/knowledge-base' },
  { key: 'prompt-optimize', icon: 'sparkles', label: '大模型提示词优化', to: '/prompt-optimize' },
]

// 兼容历史引用
export const FIXED_NAV = commonNav

// 身份专属导航定义（不含重复知识库条目）
const STUDENT_NAV = [
  { key: 'code-review', icon: 'file-text', label: '代码审查', to: '/' },
  { key: 'mind-note', icon: 'lightbulb', label: '代码思维流程笔记', to: '/mind-note' },
  { key: 'exp-outline', icon: 'book-open', label: '实验文档知识提纲', to: '/exp-outline' },
  { key: 'courseware-assist', icon: 'presentation', label: '课件辅助模块', to: '/courseware-assist' },
  { key: 'report-review', icon: 'search', label: '报告检阅模块', to: '/report-review' },
]
const ENGINEER_NAV = [
  { key: 'code-review', icon: 'file-text', label: '代码审查', to: '/' },
  { key: 'meeting-parse', icon: 'clipboard-list', label: '会议纪要解析', to: '/meeting-parse' },
  { key: 'risk-predict', icon: 'shield-alert', label: '项目风险预测分析', to: '/risk-predict' },
  { key: 'srs-generate', icon: 'file-text', label: '业务需求提取分析（SRS 生成）', to: '/srs-generate' },
  { key: 'design-generate', icon: 'puzzle', label: '概要&详细设计生成', to: '/design-generate' },
]

// 合并去重（自由者 = 学生 + 在职全部专属功能）
function mergeNav(lists) {
  const seen = new Set()
  const out = []
  lists.forEach((list) => list.forEach((it) => {
    if (!seen.has(it.key)) { seen.add(it.key); out.push(it) }
  }))
  return out
}
const FREELANCE_NAV = mergeNav([STUDENT_NAV, ENGINEER_NAV])

// 通用快捷卡（首页固定顺序，不随排序变化）
export const COMMON_QUICK_CARDS = [
  { key: 'knowledge-base', icon: 'lock', title: '私有知识库管理', desc: '导入内部规范文档，作为分析辅助证据源', to: '/knowledge-base' },
  { key: 'prompt-optimize', icon: 'sparkles', title: '大模型提示词优化', desc: '优化提示词并给出模型 / 技能 / 插件建议', to: '/prompt-optimize' },
]

// 身份专属功能卡片元信息（首页按排序渲染）
export const CARD_META = {
  'code-review': { icon: 'file-text', title: '代码审查', desc: '上传 / 选择项目，执行代码审查与证据核验', to: '/' },
  'mind-note': { icon: 'lightbulb', title: '代码思维流程笔记', desc: '基于项目代码梳理执行流程与知识点', to: '/mind-note' },
  'exp-outline': { icon: 'book-open', title: '实验文档知识提纲', desc: '导入实验文档，生成知识提纲与知识点', to: '/exp-outline' },
  'courseware-assist': { icon: 'presentation', title: '课件辅助模块', desc: '生成知识框架笔记（纯文字 / 文档结构版）', to: '/courseware-assist' },
  'report-review': { icon: 'search', title: '报告检阅模块', desc: '逐条输出风险清单（位置 / 问题 / 建议）', to: '/report-review' },
  'meeting-parse': { icon: 'clipboard-list', title: '会议纪要解析', desc: '解析会议纪要，输出需求与风险', to: '/meeting-parse' },
  'risk-predict': { icon: 'shield-alert', title: '项目风险预测分析', desc: '结合代码与知识库预判潜在风险', to: '/risk-predict' },
  'srs-generate': { icon: 'file-text', title: '业务需求提取分析（SRS 生成）', desc: '提取结构化 SRS 需求文档', to: '/srs-generate' },
  'design-generate': { icon: 'puzzle', title: '概要&详细设计生成', desc: '基于 SRS 生成概要设计与详细设计', to: '/design-generate' },
}

export const IDENTITY_CONFIGS = {
  // 计算机专业学生
  student: {
    banner: '面向课程作业、课设、实验项目，侧重代码学习、知识点梳理、缺陷排查、课件与报告辅助',
    identityNav: STUDENT_NAV,
    navItems: STUDENT_NAV,
    templates: ['审查硬编码密钥与敏感信息', '检查异常处理缺失', '分析项目可维护性风险'],
    goalPlaceholder: '例如：审查上传代码中的硬编码密钥与异常处理缺失',
  },
  // 在职程序员（额外可见 SRS 需求分析、概要&详细设计生成）
  engineer: {
    banner: '面向真实业务项目，侧重风险预判、需求拆解、会议纪要解析、需求与设计文档生成',
    identityNav: ENGINEER_NAV,
    navItems: ENGINEER_NAV,
    templates: ['预判上线前的业务与技术风险', '梳理接口鉴权与权限校验缺口', '评估异常处理与日志完备性'],
    goalPlaceholder: '例如：预判本项目上线前的业务风险与鉴权缺口',
  },
  // 自由开发者（默认加载全部学生 + 在职专属功能模块）
  freelance: {
    banner: '自由开发者：默认加载全部学生 / 在职专属功能模块，可在专属分组内自由拖拽排序',
    identityNav: FREELANCE_NAV,
    navItems: FREELANCE_NAV,
    templates: ['审查硬编码密钥与敏感信息', '预判项目潜在风险', '检查异常处理与可维护性'],
    goalPlaceholder: '例如：审查上传代码中的安全风险与异常处理缺失',
  },
}

// 取当前身份配置（无身份时回退 freelance）
export function getIdentityConfig(identityKey) {
  return IDENTITY_CONFIGS[identityKey] || IDENTITY_CONFIGS.freelance
}

// 取当前身份专属导航（默认顺序，无排序）；无身份回退 freelance
export function getIdentityNav(identityKey) {
  return getIdentityConfig(identityKey).identityNav || []
}

// ===================== 拖拽排序：持久化与重排（按身份隔离）=====================
// 排序变更版本号：侧栏拖拽保存后自增，首页据此实时刷新快捷卡顺序
export const orderVersion = ref(0)

const ORDER_PREFIX = 'codelens:identity:'
function orderStorageKey(ek) { return `${ORDER_PREFIX}${ek}:order` }
function effectiveKey(k) { return IDENTITY_CONFIGS[k] ? k : 'freelance' }

// 默认顺序 = 该身份专属导航的 key 顺序
export function getDefaultOrder(identityKey) {
  return getIdentityNav(effectiveKey(identityKey)).map((i) => i.key)
}

// 读取自定义顺序：本地优先；不在存储中的新增模块追加末尾
export function getCustomOrder(identityKey) {
  const ek = effectiveKey(identityKey)
  const def = getDefaultOrder(ek)
  let stored = []
  try {
    const raw = localStorage.getItem(orderStorageKey(ek))
    stored = raw ? JSON.parse(raw) : []
  } catch { stored = [] }
  if (!Array.isArray(stored)) stored = []
  const order = stored.filter((x) => def.includes(x))
  def.forEach((x) => { if (!order.includes(x)) order.push(x) })
  return order
}

// 保存自定义顺序（清理非法 key，追加缺失 key），并触发版本号
export function setCustomOrder(identityKey, orderArr) {
  const ek = effectiveKey(identityKey)
  const def = getDefaultOrder(ek)
  const clean = (Array.isArray(orderArr) ? orderArr : []).filter((x) => def.includes(x))
  def.forEach((x) => { if (!clean.includes(x)) clean.push(x) })
  try { localStorage.setItem(orderStorageKey(ek), JSON.stringify(clean)) } catch { /* ignore */ }
  orderVersion.value++
  return clean
}

// 按自定义顺序返回专属导航项（含新增模块追加末尾兜底）
export function getOrderedIdentityNav(identityKey) {
  const ek = effectiveKey(identityKey)
  const nav = IDENTITY_CONFIGS[ek].identityNav || []
  const order = getCustomOrder(ek)
  const map = new Map(nav.map((i) => [i.key, i]))
  const out = order.map((key) => map.get(key)).filter(Boolean)
  nav.forEach((i) => { if (!out.includes(i)) out.push(i) })
  return out
}

// 清除某身份排序（用于测试/重置）
export function resetCustomOrder(identityKey) {
  const ek = effectiveKey(identityKey)
  try { localStorage.removeItem(orderStorageKey(ek)) } catch { /* ignore */ }
  orderVersion.value++
}