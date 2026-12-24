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

// ===================== 模块9：代码思维流程笔记 → 流程步骤（用于图片化）====================
export function buildMindFlowSteps(content, outline = [], goal = '') {
  const steps = []
  if (goal) steps.push({ title: '分析目标', desc: goal })
  const list = Array.isArray(outline) ? outline.filter(Boolean) : []
  if (list.length) {
    list.forEach((o, i) => {
      const t = String(o).trim()
      const short = t.length > 22 ? t.slice(0, 22) + '…' : t
      steps.push({ title: `步骤 ${i + 1}：${short}`, desc: t })
    })
  } else {
    const lines = String(content || '')
      .split(/\n+/)
      .map((s) => s.replace(/^[#>\-*\d.、\s]+/, '').trim())
      .filter((s) => s.length >= 4)
      .slice(0, 6)
    lines.forEach((t, i) => {
      const short = t.length > 22 ? t.slice(0, 22) + '…' : t
      steps.push({ title: `步骤 ${i + 1}：${short}`, desc: t })
    })
  }
  if (steps.length <= (goal ? 1 : 0)) {
    steps.push(
      { title: '问题理解', desc: '梳理代码目标、输入与输出' },
      { title: '分析思路', desc: '拆解关键流程与数据结构' },
      { title: '实现方案', desc: '确定核心逻辑与调用顺序' },
      { title: '验证方式', desc: '设计测试用例验证正确性' },
    )
  }
  return steps
}

const input = readJson()
if (!input || typeof input !== 'object') { out({ ok: false, error: 'invalid_input' }); process.exit(2) }
const title = String(input.title || '代码思维流程笔记').trim()
const goal = String(input.goal || '').trim()
const content = String(input.content || '').trim()
const outline = Array.isArray(input.outline) ? input.outline.map((x) => String(x || '').trim()).filter(Boolean) : []
if (!content && !outline.length) { out({ ok: false, error: 'empty_input', message: 'content 与 outline 至少提供一项' }); process.exit(1) }
const flow_steps = buildMindFlowSteps(content, outline, goal)
const L = [`# ${title}`, '']
if (goal) { L.push(`> 分析目标：${goal}`, '') }
if (outline.length) {
  L.push('## 提纲', '')
  outline.forEach((o, i) => L.push(`${i + 1}. ${o}`))
  L.push('')
}
L.push('## 正文', '', content || '（无正文，仅提纲与流程步骤）', '')
L.push('## 执行流程步骤', '')
flow_steps.forEach((s, i) => L.push(`${i + 1}. **${s.title}**：${s.desc}`))
out({ ok: true, flow_steps, outline, markdown: L.join('\n') })
