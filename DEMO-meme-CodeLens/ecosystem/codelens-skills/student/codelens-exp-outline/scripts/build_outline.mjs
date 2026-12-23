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

// 实验文档 → 实验知识提纲引擎（纯前端，仅基于文档原文；输出固定 7 小节 + 知识点清单 + 行号证据）
// 约束：全部信息只来源于输入文档，不脑补；文档无对应内容标注「文档未提供该部分描述」。

const EMAIL_RE = /[\w.+-]+@[\w-]+\.[\w.-]+/
const META_RE = /(大学|学院|学校|研究院|研究所|University|College|Institute|教授|副教授|讲师|作者|邮箱|E-?mail|版权|Copyright)/i
const PAGE_RE = /^(第?\s*\d+\s*页|\d+\s*\/\s*\d+|page\s*\d+)$/i

// 固定 7 小节（面板顺序以 SECTIONS 顺序为准：一…七）
const SECTIONS = [
  { key: 'goal', title: '一、实验目标与背景', kw: /(背景|目的|意义|研究|引言|简介|概述|面向|应用场景|假设|旨在)/ },
  { key: 'env', title: '二、环境与依赖准备', kw: /(运行环境|环境|操作系统|系统版本|版本|依赖|依赖库|安装|软件|工具链|目录|前置|准备|权限|硬件|配置|预检查|pip|npm|conda|jdk|python|mysql|redis|docker|node)/i },
  { key: 'steps', title: '三、核心实验步骤', kw: /(步骤|流程|操作|运行|执行|命令|首先|其次|然后|接着|最后|构造|输入|编写|编译|启动|部署|参数|第[一二三四五六七八九十]+步|创建|打开|调用|保存)/ },
  { key: 'verify', title: '四、结果验证与证据核验', kw: /(预期|预期输出|预期结果|输出|验证|校验|判定|成功|失败|日志|比对|指标|证据|核验|检查|应当|断言|assert|期望)/i },
  { key: 'questions', title: '五、思考题与拓展', kw: /(思考题|思考|拓展|进阶|延伸|优化方向|讨论|练习|习题|探究|简答|问答|为什么|为何)/ },
  { key: 'notice', title: '六、总体注意事项', kw: /(注意|风险|警告|报错|限制条件|边界|禁忌|备份|安全|性能|小心|避免|禁止|务必|建议|前提|约束|易错|不足)/ },
  { key: 'knowledge', title: '七、所需知识模块', kw: /(知识点|知识|理论|原理|概念|基础|前置知识|掌握|了解|技术点|算法|机制|模型)/ },
]
// 归类优先级：先判定语义更强的板块，最后才归步骤（默认）
const ORDER = ['goal', 'questions', 'verify', 'notice', 'env', 'knowledge', 'steps']

function isNoiseLine(t) {
  const s = String(t || '').trim()
  if (!s) return true
  if (s.length <= 2) return true
  if (EMAIL_RE.test(s)) return true
  if (META_RE.test(s) && s.length <= 40) return true
  if (PAGE_RE.test(s)) return true
  return false
}

function splitUnits(text) {
  const lines = String(text || '').split(/\r?\n/)
  const units = []
  lines.forEach((raw, i) => {
    const line = raw.trim()
    if (!line || isNoiseLine(line)) return
    const parts = line.split(/(?<=[。！？；;])|(?<=[.?!])\s+/).map((s) => s.trim()).filter(Boolean)
    ;(parts.length ? parts : [line]).forEach((p) => { if (p.trim()) units.push({ text: p.trim(), line: i + 1 }) })
  })
  return { units, totalLines: lines.length }
}

function matchSection(t) {
  for (const key of ORDER) {
    const sec = SECTIONS.find((s) => s.key === key)
    if (sec && sec.kw.test(t)) return key
  }
  return null
}

// 章节标题行（一、xxx /（一）xxx / 1. xxx / 第X章）——作为分段提示，不进入正文
const HEADING_RE = /^(第?[一二三四五六七八九十百]+[、.．]\s*|第[一二三四五六七八九十百\d]+[章节部分]\s*|[（(][一二三四五六七八九十\d]+[)）]\s*|\d+[.、)]\s*[^\d\s])/
function isHeadingLine(t) {
  return HEADING_RE.test(t) && t.length <= 30 && !/[。！？]$/.test(t)
}
// 文档/实验标题行（实验一 xxx、实验指导书、实验报告）——跳过
function isDocTitle(t) {
  return t.length <= 24 && !/[。！？，,；;]/.test(t) && /^(实验指导|实验报告|实验[一二三四五六七八九十\d])/.test(t)
}

function extractKnowledgePoints(units) {
  const kp = []
  const seen = new Set()
  const re = /([\u4e00-\u9fa5A-Za-z0-9]{2,20}?(?:原理|算法|格式|协议|机制|模型|框架|编码|序列化|哈希|指纹|解析|正则|规则|规范|接口|组件|模式|库|API))/g
  units.forEach((u) => {
    let m
    const r = new RegExp(re.source, 'g')
    while ((m = r.exec(u.text)) !== null) {
      const t = m[1].trim()
      if (t.length >= 3 && !seen.has(t)) { seen.add(t); kp.push({ point: t, evidence_id: `KP-${u.line}`, line: u.line }) }
    }
  })
  return kp
}

export function buildExpOutline(text, options = {}) {
  const { units, totalLines } = splitUnits(text)
  const fileName = options.fileName || '实验文档'
  const buckets = {}
  SECTIONS.forEach((s) => { buckets[s.key] = [] })
  const seen = new Set()
  let hint = null
  units.forEach((u) => {
    const t = u.text
    if (isDocTitle(t)) return
    if (isHeadingLine(t)) { const h = matchSection(t); if (h) hint = h; return }
    const key = matchSection(t) || hint || 'steps'
    const norm = t.replace(/\s+/g, '')
    if (seen.has(key + '|' + norm)) return
    seen.add(key + '|' + norm)
    buckets[key].push(u)
  })

  const sections = SECTIONS.map((s) => {
    const list = buckets[s.key]
    const items = list.length
      ? list.map((it) => ({ text: it.text, line: it.line }))
      : [{ text: '文档未提供该部分描述', line: 0, missing: true }]
    return { key: s.key, title: s.title, items }
  })

  const kp = extractKnowledgePoints(units)
  const knowledgePoints = kp.length ? kp.slice(0, 24) : [{ point: '文档未列出明确知识点', evidence_id: '', line: 0, missing: true }]

  // 证据：每小节行号区间聚合（P1-5：本地规则提取，未经后端脚本核验 → 待核验）
  const evidence = []
  sections.forEach((sec) => {
    const linesArr = sec.items.filter((it) => it.line > 0).map((it) => it.line)
    if (!linesArr.length) return
    evidence.push({
      file_path: fileName,
      line_start: Math.min(...linesArr),
      line_end: Math.max(...linesArr),
      evidence_id: `EV-${sec.key}`,
      check_passed: false,
      pending: true,
      source: 'local-rule',
      purpose: sec.title,
      check_reason: '本地规则提取，未经后端独立脚本核验',
    })
  })
  // 文档内显式证据引用（文件:行号-行号）——本地提取，未经后端核验，统一标记待核验
  let em
  const seenEv = new Set()
  const reExplicit = /([\w./-]+\.(?:py|java|js|ts|c|cpp|go|txt|md|json|csv|sql))[：:]\s*(\d+)\s*[-~]\s*(\d+)/g
  while ((em = reExplicit.exec(String(text || ""))) !== null) {
    const fp = em[1]
    const s = Number(em[2])
    const e = Number(em[3])
    const id = `EV-${fp}-${s}-${e}`
    if (seenEv.has(id)) continue
    seenEv.add(id)
    const bad = s < 1 || e > totalLines || s > e
    evidence.push({
      file_path: fp,
      line_start: s,
      line_end: e,
      evidence_id: id,
      check_passed: false,
      pending: true,
      source: 'local-rule',
      purpose: '文档显式证据引用（本地提取，未经核验）',
      check_reason: bad ? '行号越界或区间非法' : '本地规则提取，未经后端独立脚本核验',
    })
  }

  return { sections, knowledgePoints, evidence_refs: evidence, fileName, totalLines }
}

export function buildExpOutlineMarkdown(model) {
  const L = ['# 实验知识提纲（结构化 7 小节）', '']
  ;(model.sections || []).forEach((s) => {
    L.push(`## ${s.title}`)
    s.items.forEach((it) => L.push(`- ${it.text}`))
    L.push('')
  })
  L.push('---', '# 知识点清单')
  ;(model.knowledgePoints || []).forEach((k) => L.push(`- ${k.point}`))
  L.push('', '---', '# 证据引用')
  ;(model.evidence_refs || []).forEach((e) => {
    const status = e.source === 'local-rule'
      ? '🔶 规则提取·未经核验'
      : (e.check_passed ? '✅ 核验通过' : '⚠️ 待确认')
    const extra = e.check_reason ? `（${e.check_reason}）` : ''
    L.push(`- ${e.file_path}:${e.line_start}-${e.line_end}　证据ID=${e.evidence_id}　${status}${extra}`)
  })
  return L.join('\n')
}
const text = readText()
if (!text.trim()) { out({ ok: false, error: 'empty_input', message: '请提供实验文档文本' }); process.exit(1) }
const model = buildExpOutline(text, { fileName: arg('name', '实验文档') })
out({ ok: true, model, markdown: buildExpOutlineMarkdown(model) })
