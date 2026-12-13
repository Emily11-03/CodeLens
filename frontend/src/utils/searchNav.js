// 全局搜索统一跳转与定位协议（N-1 / P1-04）
// 三类结果统一携带查询词 q 与定位标识：
//   项目：/projects/:id?q=&task=<taskId>  → 项目详情滚动并高亮目标任务
//   任务：/tasks/:id/report?q=&focus=      → 报告页滚动到指定段落
//   文档：/knowledge-base?q=&doc=<docId>   → 知识库筛选并打开目标文档
// 接收页负责消费参数；发送页禁止自行拼接零散 query。

// 报告页可定位段落（focus 取值 → 稳定段落 id，P2-08：按 id 定位，标题文案变化不失效）
export const FOCUS_SECTION = {
  overview: 'sec-overview',
  findings: 'sec-findings',
  evidence: 'sec-evidence',
  requirements: 'sec-requirements',
  pending: 'sec-pending',
}

export const DEFAULT_TASK_FOCUS = 'findings'

function cleanQuery(query) {
  return Object.fromEntries(
    Object.entries(query).filter(([, v]) => v !== undefined && v !== null && v !== ''),
  )
}

export function projectTarget(id, { q = '', taskId = '' } = {}) {
  return { path: `/projects/${id}`, query: cleanQuery({ q, task: taskId }) }
}

export function taskTarget(id, { q = '', focus = DEFAULT_TASK_FOCUS } = {}) {
  return { path: `/tasks/${id}/report`, query: cleanQuery({ q, focus }) }
}

export function knowledgeTarget(id, title = '', q = '') {
  return { path: '/knowledge-base', query: cleanQuery({ q: q || title, doc: id }) }
}

// 报告页 focus → 稳定段落 id（无匹配返回空串）
export function focusSection(focus) {
  return FOCUS_SECTION[focus] || ''
}