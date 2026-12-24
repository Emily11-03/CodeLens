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

// ===================== 模块2：SRS 需求提取 =====================
export function analyzeSrsMissing(text) {
  const t = String(text || '').trim()
  const missing = []
  if (!t) return ['业务描述 / 会议纪要内容']
  if (t.length < 30) missing.push('业务背景与目标描述（当前内容过短）')
  if (!/(角色|用户|管理员|运营|客户|人员|actor|使用者)/i.test(t)) missing.push('用户角色 / 使用者')
  if (!/(功能|需求|支持|能够|可以|实现|模块|流程)/.test(t)) missing.push('核心功能需求')
  if (!/(性能|安全|可用|并发|兼容|非功能|响应|权限)/.test(t)) missing.push('非功能需求（性能 / 安全等）')
  return missing
}

export function generateSrs(text, meta = {}) {
  const t = String(text || '').trim()
  const sentences = t.split(/[。；;.\n]/).map((s) => s.trim()).filter((s) => s.length > 3)
  const funcs = sentences.length ? sentences : [t]

  const L = []
  L.push('# 软件需求规格说明书（SRS）', '')
  if (meta.project) L.push(`- 关联项目：${meta.project}`)
  if (meta.tags && meta.tags.length) L.push(`- 参考知识库标签：${meta.tags.join('、')}`)
  L.push(`- 生成时间：${meta.now || new Date().toLocaleString()}`, '')
  L.push('## 1. 业务目标')
  L.push(funcs[0] || t, '')
  L.push('## 2. 用户角色')
  L.push('- 主要使用者：' + (meta.role || '待确认'))
  L.push('- 次要使用者：待确认', '')
  L.push('## 3. 功能需求')
  funcs.forEach((f, i) => L.push(`${i + 1}. ${f}`))
  L.push('', '## 4. 非功能需求')
  L.push('- 性能：待确认（并发量 / 响应时间）')
  L.push('- 安全：需满足身份鉴权与数据访问控制')
  L.push('- 可用性 / 兼容性：待确认', '')
  L.push('## 5. 约束条件')
  L.push('- 技术栈与环境约束：待确认')
  L.push('- 合规与安全约束：待确认', '')
  L.push('## 6. 风险与待确认')
  L.push('- 需求中部分信息缺失，已标注「待确认」，需业务方补充后再进入设计环节')
  return L.join('\n')
}

const text = readText()
if (!text.trim()) { out({ ok: false, error: 'empty_input', message: '请提供业务描述文本' }); process.exit(1) }
const tags = arg('tags') ? arg('tags').split(',').map((s) => s.trim()).filter(Boolean) : []
const missing = analyzeSrsMissing(text)
const srs = generateSrs(text, { project: arg('project'), tags, role: arg('role'), now: arg('now') || undefined })
out({ ok: true, missing, srs })
