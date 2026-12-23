import fs from 'node:fs'

function arg(name, def = '') {
  const i = process.argv.indexOf('--' + name)
  if (i >= 0 && process.argv[i + 1] !== undefined && !process.argv[i + 1].startsWith('--')) return process.argv[i + 1]
  return def
}
function readText() {
  const f = arg('file')
  if (f) return fs.readFileSync(f, 'utf8')
  if (!process.stdin.isTTY) return fs.readFileSync(0, 'utf8')
  return ''
}
function readJson() {
  const f = arg('file')
  const raw = f ? fs.readFileSync(f, 'utf8') : fs.readFileSync(0, 'utf8')
  return JSON.parse(raw)
}
function out(obj) { process.stdout.write(JSON.stringify(obj, null, 2) + '\n') }

// ===================== 模块7：会议纪要 → 概要/详细设计 & 测试需求（前端规则补充）=====================
// 业务需求分组：已确认项 / 待完善项
export function groupMeetingRequirements(requirements = []) {
  const confirmed = []
  const pending = []
  requirements.forEach((r, i) => {
    const isPending = r.pending || /待确认|待完善|待定|不明确|未明确/i.test(String(r.status || ''))
    const item = { no: i + 1, text: r.item, status: r.status || '', evidence_id: r.evidence_id }
    if (isPending) pending.push(item)
    else confirmed.push(item)
  })
  return { confirmed, pending }
}

// 概要设计 / 详细设计方案（基于会议需求条目前端规则生成）
export function generateMeetingDesign(result = {}) {
  const reqs = result.requirements || []
  const L = []
  L.push('## 概要设计')
  L.push('### 模块划分')
  if (reqs.length) reqs.forEach((r, i) => L.push(`${i + 1}. ${r.item}`))
  else L.push('1. 待补充需求条目后再划分模块')
  L.push('### 数据流与交互')
  L.push('- 用户输入 → 需求解析 → 模块处理 → 结果产出 → 证据核验')
  L.push('## 详细设计')
  L.push('### 接口 / 组件设计')
  if (reqs.length) reqs.forEach((r, i) => L.push(`- 组件 ${i + 1}：${r.item}`))
  else L.push('- 待补充需求后细化组件')
  L.push('### 关键流程')
  L.push('- 输入校验 → 业务处理 → 结果持久化 → 返回响应')
  L.push('### 异常处理')
  L.push('- 非法输入 / 依赖不可用 / 超时 分别返回明确错误信息')
  L.push('')
  L.push('> 说明：以上概要 / 详细设计方案由前端规则引擎基于会议纪要需求条目自动补充生成，仅供参考；完整设计能力见未来规划。')
  return L.join('\n')
}

// 详细测试需求（含环境因素）
export function generateMeetingTest(result = {}) {
  const reqs = result.requirements || []
  const risks = result.risks || []
  const L = []
  L.push('## 测试需求')
  L.push('### 功能测试')
  if (reqs.length) reqs.forEach((r, i) => L.push(`- 用例 ${i + 1}：验证「${r.item}」`))
  else L.push('- 待补充需求后设计用例')
  L.push('### 非功能测试')
  L.push('- 性能：并发量 / 响应时间（待确认具体指标）')
  L.push('- 安全：身份鉴权、数据访问控制')
  L.push('- 兼容性：待确认目标环境')
  L.push('### 测试环境')
  L.push('- 硬件 / 操作系统：待确认')
  L.push('- 依赖与版本：待确认')
  L.push('- 测试数据：依据需求构造正常 / 边界 / 异常数据集')
  if (risks.length) {
    L.push('### 风险相关测试')
    risks.forEach((k, i) => L.push(`- 针对风险「${k.item}」（${k.level || 'medium'}）设计回归用例`))
  }
  L.push('')
  L.push('> 说明：测试需求由前端规则引擎基于会议纪要条目补充生成，仅供参考。')
  return L.join('\n')
}

const input = readJson()
if (!input || typeof input !== 'object') { out({ ok: false, error: 'invalid_input' }); process.exit(2) }
const requirements = Array.isArray(input.requirements) ? input.requirements : []
const todos = Array.isArray(input.todos) ? input.todos : []
const risks = Array.isArray(input.risks) ? input.risks : []
const result = { requirements, todos, risks }
const grouped = groupMeetingRequirements(requirements)
const design_markdown = generateMeetingDesign(result)
const test_markdown = generateMeetingTest(result)
const L = ['# 会议纪要解析结果', '', '## 业务需求']
if (grouped.confirmed.length) {
  L.push('### 已确认')
  grouped.confirmed.forEach((r) => L.push(`- ${r.no}. ${r.text}${r.status ? `（${r.status}）` : ''}`))
}
if (grouped.pending.length) {
  L.push('### 待确认')
  grouped.pending.forEach((r) => L.push(`- ${r.no}. ${r.text}${r.status ? `（${r.status}）` : ''}`))
}
if (!grouped.confirmed.length && !grouped.pending.length) L.push('- （无）')
L.push('', '## 待办事项')
if (todos.length) todos.forEach((t) => L.push(`- ${t.item || ''}${t.owner ? `（负责人：${t.owner}）` : ''}`))
else L.push('- （无）')
L.push('', '## 风险')
if (risks.length) risks.forEach((r) => L.push(`- [${r.level || 'medium'}] ${r.item || ''}`))
else L.push('- （无）')
out({ ok: true, grouped, summary_markdown: L.join('\n'), design_markdown, test_markdown })
