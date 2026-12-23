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

// ===================== 模块8：项目风险预测 → 详细说明描述版 =====================
export function expandRiskDetail(risk = {}) {
  const title = risk.title || '潜在风险'
  const desc = risk.description || ''
  const levelText = { high: '高', medium: '中', low: '低' }[risk.level] || '中'
  return {
    cause: desc || `与「${title}」相关的实现、依赖或流程存在不确定性`,
    impact: `${levelText}风险：可能影响「${title}」相关功能的正确性、稳定性与交付进度`,
    trigger: '当相关代码路径被调用、依赖发生变更或出现并发 / 异常场景时触发',
    mitigation: '补充单元测试与边界用例、增加监控与降级策略、评审相关代码路径',
  }
}

const input = readJson()
if (!input || typeof input !== 'object') { out({ ok: false, error: 'invalid_input' }); process.exit(2) }
const risks = Array.isArray(input.risks) ? input.risks : []
if (!risks.length) { out({ ok: false, error: 'empty_input', message: 'risks 至少提供一条风险' }); process.exit(1) }
const levelText = { high: '高', medium: '中', low: '低' }
const risk_level = String(input.risk_level || 'medium')
const expanded = risks.map((r, i) => ({
  no: i + 1,
  title: String(r.title || '潜在风险'),
  level: String(r.level || 'medium'),
  description: String(r.description || ''),
  ...expandRiskDetail(r),
}))
const L = ['# 项目风险预测', '', `- 综合风险等级：${levelText[risk_level] || risk_level}（${risk_level}）`, '']
expanded.forEach((r) => {
  L.push(`## ${r.no}. [${r.level}] ${r.title}`)
  if (r.description) L.push(`- 风险说明：${r.description}`)
  L.push(`- 可能原因：${r.cause}`)
  L.push(`- 可能影响：${r.impact}`)
  L.push(`- 触发条件：${r.trigger}`)
  L.push(`- 缓解建议：${r.mitigation}`, '')
})
out({ ok: true, risk_level, risks: expanded, markdown: L.join('\n') })
