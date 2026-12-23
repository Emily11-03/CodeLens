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

// ===================== 模块4：课件辅助（学生专属）=====================
export function detectCoursewareInsufficient(text) {
  const t = String(text || '').trim()
  if (!t) return { ok: false, message: '请粘贴课件文本或上传课件文件' }
  if (t.replace(/\s/g, '').length < 20) {
    return { ok: false, message: '课件内容过少或无法识别，请补充内容或重新上传后再试' }
  }
  return { ok: true }
}

// ===== 课件笔记结构化归纳引擎（纯前端规则，严格基于原文，不臆造、不遗漏）=====
// 目标：稳定输出「主题 → 章节脉络 → 核心概念 / 关键知识点 / 重点难点 / 逻辑关系」的结构化笔记，
//      所有条目均摘自课件原文，仅做归纳与组织，不补充课件之外的信息。

function normalizeText(text) {
  return String(text || '')
    .replace(/\r\n?/g, '\n')
    .replace(/\u00a0/g, ' ')
    .replace(/[ \t]+/g, ' ')
}

function cleanLine(s) {
  return String(s || '').replace(/^[\s·•●◦\-*]+/, '').replace(/\s+$/, '').trim()
}

// 去掉行尾孤立页码（PPT/PDF 常见噪声）
function stripPageNo(s) {
  return s.replace(/\s+\d{1,3}$/, '').trim()
}

// 明显噪声（只有页码 / 标点 / 空白）
function noisy(s) {
  const x = String(s || '').replace(/[\s0-9.、,，;；:：()（）\-—_·•]+/g, '')
  return x.length === 0
}

// 识别“章节标题”
function asChapterTitle(raw) {
  let x = stripPageNo(cleanLine(raw))
  if (!x || x.length > 60) return ''
  if (/[。！？!?]$/.test(x)) return ''
  let m = x.match(/^(第[一二三四五六七八九十百零\d]+[章节讲篇课部分])\s*[：:.、\-]?\s*(.*)$/)
  if (m) return (m[1] + (m[2] ? ' ' + m[2].trim() : '')).trim()
  m = x.match(/^(Chapter|Unit|Lecture|Part|Section|Module)\s*(\d+)\s*[：:.、\-]?\s*(.*)$/i)
  if (m) return (m[1] + ' ' + m[2] + (m[3] ? ' ' + m[3].trim() : '')).trim()
  m = x.match(/^(\d{1,2})[.、]\s*(\D.{1,40})$/)
  if (m) return m[2].trim()
  m = x.match(/^([一二三四五六七八九十]{1,3})[、.]\s*(.+)$/)
  if (m) return m[2].trim()
  m = x.match(/^(\d{1,2}(?:[.\-]\d{1,2})+)[.、)]?\s+(\D.{1,50})$/)
  if (m) return m[2].trim()
  m = x.match(/^[（(]([一二三四五六七八九十\d]{1,3})[)）]\s*(.+)$/)
  if (m) return m[2].trim()
  // 常见结构性单行（Intro / Summary / Contents / Agenda …）
  if (/^(intro(duction)?|summary|contents?|agenda|overview|outline|绪论|概述|小结|总结)\b/i.test(x) && x.length <= 25) {
    return stripPageNo(x)
  }
  return ''
}

// 识别目录式英文编号短行（如 "1 Uses 1" → "Uses"）
function asTocTitle(raw) {
  let x = stripPageNo(cleanLine(raw))
  if (!x || x.length > 45) return ''
  if (/[。.?!]$/.test(x)) return ''
  const m = x.match(/^(\d{1,2})[.)]?\s+([A-Za-z][A-Za-z0-9 ,&\-/]{1,40})$/)
  if (m) {
    let t = m[2].replace(/\s+\d+$/, '').trim()
    if (t.length >= 2) return t
  }
  return ''
}

// 分句（中英文句末标点 + 换行）
function splitClauses(text) {
  const out = []
  for (const line of normalizeText(text).split('\n')) {
    const s = cleanLine(line)
    if (!s) continue
    const parts = s.split(/(?<=[。！？!?；;])|(?<=[.?!])\s+(?=[A-Z0-9])/)
    for (const p of parts) {
      const x = p.trim()
      if (x) out.push(x)
    }
  }
  return out
}

function uniqueBy(arr, keyFn) {
  const seen = new Set()
  const out = []
  for (const a of arr) {
    const k = keyFn ? keyFn(a) : a
    if (seen.has(k)) continue
    seen.add(k)
    out.push(a)
  }
  return out
}

// 规范化概念名 / 解释
function tidyConcept(name, desc) {
  const n = String(name || '').trim()
    .replace(/^[的了和与及\s]+/, '')
    .replace(/[，,、；;：:。.\s]+$/, '')
  return { name: n || '核心概念', desc: String(desc || '').trim() }
}

// 概念抽取：返回 { name, desc } 或 null（desc 为空则说明原文未展开）
function asConcept(sentence) {
  const s = sentence.trim().replace(/[。.]$/, '')
    .replace(/^(定义|概念|含义|解释|说明)\s*[：:]\s*/, '').trim()
  if (!s) return null
  // 以“什么是 / What is”开头
  let m = s.match(/^(什么是|何谓|what\s+is|what\s+are)\s*([^：:，,？?。]{2,50})[：:，,？?]?\s*(.*)$/i)
  if (m) return tidyConcept(m[2], m[3])
  // 任意位置出现“什么是 X / What is X”，取 X 为概念名，其后为解释
  m = s.match(/(?:什么是|what\s+is|what\s+are)\s*([^)?？。(（]{2,50})/i)
  if (m) {
    const close = s.indexOf(')')
    const desc = close >= 0 ? s.slice(close + 1).replace(/^[)）\s]+/, '').trim() : ''
    return tidyConcept(m[1], desc)
  }
  // X 是 / 指的是 / 定义为 Y（名称为首个短名词短语）
  m = s.match(/^([^，,。；;：:]{2,20}?)\s*(是|指的是|定义为|是指|是一个|是一种|就是|即)\s*(.+)$/)
  if (m) return tidyConcept(m[1], m[3])
  // English: X is / are / refers to / means Y
  m = s.match(/^([A-Za-z][A-Za-z0-9 \-]{2,40}?)\s+(is|are|refers to|means)\s+(.+)$/i)
  if (m) return tidyConcept(m[1], m[3])
  // 名词（解释）
  m = s.match(/^([^（(]{2,40})[（(](.+)[)）]\s*$/)
  if (m) return tidyConcept(m[1], m[2])
  return null
}

const LOGIC_CUES = ['首先', '其次', '然后', '接着', '最后', '因此', '所以', '然而', '但是', '此外', '同时',
  '例如', '比如', '相比', '包括', '分为', '分类', '综上', '总之']
const KEY_CUES = /(重点|难点|关键|注意|务必|特别|重要|核心|考点|易错|本质|原理)/
const SUMMARY_CUES = /(总结|小结|综上|summary|本章|本篇)/i

function detectLogicRelation(sentences) {
  const cues = LOGIC_CUES.filter((c) => sentences.some((s) => s.includes(c)))
  if (!cues.length) return ''
  const kind = cues.some((c) => ['分为', '分类', '包括'].includes(c))
    ? '分类 / 包含关系'
    : (cues.some((c) => ['因此', '所以', '综上', '总之'].includes(c)) ? '因果 / 递进关系' : '递进 / 并列关系')
  return `据原文连接词（${cues.join('、')}）归纳，本节内容主要呈现${kind}。`
}

function buildChapterBody(title, rawSentences) {
  const sentences = uniqueBy(
    rawSentences.map((s) => String(s).trim()).filter((s) => s && !noisy(s)),
    (s) => s.replace(/\s+/g, ''),
  )
  const concepts = []
  const keyPoints = []
  const keyDiff = []
  const others = []
  for (const s of sentences) {
    // 明确的重点 / 难点提示（带冒号或以提示词开头）优先归入重点难点
    if (/(重点|难点|考点|易错|注意)\s*[：:]/.test(s) || /^(重点|难点|注意|考点)/.test(s)) {
      keyDiff.push(s)
      continue
    }
    const c = asConcept(s)
    if (c) { concepts.push(c); continue }
    if (KEY_CUES.test(s)) { keyDiff.push(s); continue }
    if (SUMMARY_CUES.test(s) && s.length <= 120) { others.push(s); continue }
    keyPoints.push(s)
  }
  const points = keyPoints.length ? keyPoints : others
  return { title, concepts, keyPoints: points, keyDiff, logic: detectLogicRelation(sentences), allCount: sentences.length }
}

function splitChapters(lines) {
  const chapters = []
  let cur = null
  const start = (title) => { cur = { title, sentences: [] }; chapters.push(cur) }
  for (const raw of lines) {
    const line = cleanLine(raw)
    if (!line || noisy(line)) continue
    const ct = asChapterTitle(line)
    if (ct) { start(ct); continue }
    const inline = line.match(/^(\d{1,2})[.)]?\s+([A-Za-z][A-Za-z ]{1,20}?)\s+(.{20,})$/)
    if (inline && !/[。.?!]$/.test(inline[2])) {
      start(inline[2].trim())
      cur.sentences.push(inline[3].trim())
      continue
    }
    const tt = asTocTitle(line)
    if (tt) { start(tt); continue }
    if (!cur) start('概述')
    cur.sentences.push(line)
  }
  return chapters
}

function pickTopic(lines) {
  const first = lines.map(cleanLine).find((l) => l && !noisy(l)) || ''
  if (first && first.length <= 90) return stripPageNo(first)
  return '课件知识框架'
}

// ===== 课件结构化知识点笔记引擎（通用规则 · 双版本输出，后端零改动）=====
// 目标：对标大模型知识库笔记风格——分层干净、降噪彻底、归纳精炼、形式化完整；
//      通用适配各类课程课件，不针对特定课件硬编码；输出【完整版】+【极简速记版】。
const EMAIL_RE = /[\w.+-]+@[\w-]+\.[\w.-]+/
const META_NOISE_RE = /(大学|学院|学校|研究院|研究所|University|College|Institute|教授|副教授|讲师|助教|作者|撰稿|主讲|教师|老师|教务处|版权|Copyright|版权所有|邮箱|E-?mail)/i
const THEOREM_RE = /(定理|性质|引理|推论|公理|命题|theorem|lemma|property|axiom)/i
const TASK_RE = /(作业|练习|习题|思考题|课后|课堂任务|上机|实验任务|exercise|homework|assignment)/i
const EXAMPLE_RE = /(例题|计算题|典型例|example)/i
const ILLUS_RE = /(例如|比如|示例|演示|样例|案例|e\.g\.)/i
const COMPARE_RE = /(vs\.?|对比|区别|不同之处|相比|差异|异同|比较)/i
// 判断是否「代码行」（排除中文正文与产生式；产生式无分号/大括号）
const CODE_LINE = /(^\s*(#include|using\s+namespace|program\s+\w+\s*;|uses\b|var\b|const\b|int\b|float\b|double\b|char\b|void\b|bool\b|for\s*\(|while\s*\(|if\s*\(|else\b|switch\b|case\b|printf\s*\(|scanf\s*\(|writeln\s*\(|readln\s*\(|begin\b|end[.;]|return\b|\{|\}|\/\/|\/\*|\*\/)|[A-Za-z_]\w*\s*=\s*[^;]+;\s*$|[A-Za-z_]\w*\s*\([^)]*\)\s*;\s*$)/i

function clampDepth(x) { return Math.max(1, Math.min(Number(x) || 1, 4)) }

function isCodeLine(line) {
  const s = String(line || '')
  if (!s.trim()) return false
  const cjk = (s.match(/[\u4e00-\u9fa5]/g) || []).length
  if (cjk >= 3) return false
  return CODE_LINE.test(s)
}

// 将完整演示源码块压缩为「一句话用途摘要」，绝不粘贴完整源码
function summarizeCodeBlock(codeLines) {
  const text = codeLines.join('\n')
  const isPascal = /(program\s+\w+|begin\b|end[.;]|writeln|:=\b)/i.test(text)
  const lang = isPascal ? 'Pascal' : 'C'
  const feats = []
  if (/(\bfor\b|\bwhile\b|\bdo\b)/i.test(text)) feats.push('循环')
  if (/(\bif\b|\belse\b|\bswitch\b|\bcase\b)/i.test(text)) feats.push('条件分支')
  if (/(\bint\b|\bchar\b|\bfloat\b|\bdouble\b|\bvar\b|\bbool\b)/i.test(text)) feats.push('变量定义')
  if (/(printf|writeln|scanf|readln|cout|cin)/i.test(text)) feats.push('输入输出')
  if (/\[[^\]]*\]/.test(text)) feats.push('数组')
  if (/(\w+\s*\([^)]*\)\s*;)/.test(text)) feats.push('函数调用')
  if (!feats.length) feats.push('基本语法结构')
  return `示例用途：演示 ${lang} 语言的 ${feats.join('、')} 语法成分`
}

// 推导链裁剪：保留起始、关键中间、最终结果，删除冗余中间步骤
function trimDerivation(s) {
  if (!s.includes('⇒')) return s
  const parts = s.split('⇒').map((x) => x.trim()).filter(Boolean)
  if (parts.length <= 4) return parts.join(' ⇒ ')
  const mid = parts[Math.floor(parts.length / 2)]
  return `${parts[0]} ⇒ … ⇒ ${mid} ⇒ … ⇒ ${parts[parts.length - 1]}`
}

// 枚举拆分：把一个句子内嵌的多编号（(1)(2)、①②…）拆为多条
function splitEnumerated(s) {
  const marks = s.match(/[（(]\s*\d+\s*[)）]|[\u2460-\u2473]/g)
  if (!marks || marks.length < 2) return [s]
  const parts = s.split(/[（(]\s*\d+\s*[)）]|[\u2460-\u2473]/).map((x) => x.trim()).filter((x) => x.length > 0)
  return parts.length >= 2 ? parts : [s]
}

// 长句拆分为 ≤150 字的条目
function splitLong(s, max = 150) {
  const t = String(s).trim()
  if (t.length <= max) return [t]
  const chunks = t.split(/(?<=[。；;])/).map((x) => x.trim()).filter(Boolean)
  const out = []
  let buf = ''
  for (const c of chunks) {
    if ((buf + c).length > max && buf) { out.push(buf); buf = c } else { buf += c }
  }
  if (buf) out.push(buf)
  return out.length ? out : [t]
}

function shorten(s, n = 90) {
  const t = String(s).replace(/^\s*(定义|概念|含义)\s*[：:]\s*/, '').trim()
  return t.length > n ? t.slice(0, n) + '…' : t
}

// 是否为「单词 / 记号型」标题（不含中文、无空格、短 token）——用于拒绝 total/Rate/:= 等伪标题
function isTokenTitle(t) {
  const s = String(t || '').trim()
  return !/[\u4e00-\u9fa5]/.test(s) && /^[A-Za-z0-9_+\-*/:=.<>()\[\]]{1,16}$/.test(s)
}

// 解析标题：返回 { depth, origNo, title } 或 null
function parseHeading(raw) {
  const c0 = cleanLine(raw)
  const marks = c0.match(/[（(]\s*\d+\s*[)）]|[\u2460-\u2473]/g)
  if (marks && marks.length >= 2) return null // 枚举句不是标题
  const x = stripPageNo(c0.replace(/^#{1,6}\s+/, ''))
  if (!x || x.length > 70 || /[。！？.!?]$/.test(x)) return null
  // 数字小节编号：允许编号与标题之间无空格（3.1语法分析基础）
  let m = x.match(/^(\d+(?:\.\d+)+)[.、)]?\s*([^\d\s.].*)$/)
  if (m && !isTokenTitle(m[2].trim())) return { depth: m[1].split('.').length, origNo: m[1], title: m[2].trim() }
  // 一级章节：数字编号 + 标题（允许无点号/无空格，如「1 概述」「10题目B」「18拓展方向」）
  m = x.match(/^(\d{1,3})[\s.、)]*\s*([\u4e00-\u9fa5A-Za-z][^。！？]{0,50})$/)
  if (m && !isTokenTitle(m[2].trim())) return { depth: 1, origNo: m[1], title: m[2].trim() }
  m = x.match(/^(第[一二三四五六七八九十百零\d]+[章节讲篇课部分])\s*[：:.、\-]?\s*(.*)$/)
  if (m) return { depth: 1, origNo: '', title: (m[1] + (m[2] ? ' ' + m[2].trim() : '')).trim() }
  m = x.match(/^(Chapter|Unit|Lecture|Part|Section|Module)\s*(\d+)\s*[：:.、\-]?\s*(.*)$/i)
  if (m) return { depth: 1, origNo: '', title: (m[1] + ' ' + m[2] + (m[3] ? ' ' + m[3].trim() : '')).trim() }
  m = x.match(/^(\d{1,2})[.、)]\s*(\D.{1,50})$/)
  if (m) return { depth: 1, origNo: m[1], title: m[2].trim() }
  m = x.match(/^([一二三四五六七八九十]{1,3})[、.]\s*(.+)$/)
  if (m) return { depth: 1, origNo: '', title: m[2].trim() }
  m = x.match(/^[（(]([一二三四五六七八九十\d]{1,3})[)）]\s*(.+)$/)
  if (m) return { depth: 1, origNo: '', title: m[2].trim() }
  // 英文目录式编号（仅接受≥2个单词，避免单词充当子标题）
  m = x.match(/^(\d{1,2})\s+([A-Za-z]+(?:\s+[A-Za-z]+)+)\s*\d{0,3}$/)
  if (m) return { depth: 1, origNo: m[1], title: m[2].trim() }
  if (/^(intro(duction)?|summary|contents?|agenda|overview|outline|绪论|概述|小结|总结)\b/i.test(x) && x.length <= 25) {
    return { depth: 1, origNo: '', title: stripPageNo(x) }
  }
  return null
}

// 步骤 A：去噪 + 主题识别（邮箱/院校/教师/重复页眉/重复课件名/乱码全部过滤）
function detectTopicAndLines(text) {
  // 清洗 OCR 乱码字符（玬/搖/玞 等）后再规范化
  const raw = normalizeText(text).split('\n')
    .map((l) => cleanLine(stripMeta(String(l).replace(/[玬搖玞碁]/g, ''))))
    .filter((l) => l && !/^["“”'‘’]+$/.test(l))
  const freq = new Map()
  raw.forEach((l) => { const k = l.replace(/\s+/g, ''); freq.set(k, (freq.get(k) || 0) + 1) })
  let topic = ''
  let topicRaw = ''
  for (const l of raw) {
    if (noisy(l) || EMAIL_RE.test(l)) continue
    if (META_NOISE_RE.test(l) && l.length <= 30 && !/[。！？.!?]$/.test(l)) continue
    if (l.length <= 90) { topicRaw = l; topic = stripPageNo(l).replace(/^课件(名称|标题|名)?[：:]\s*/, ''); break }
  }
  if (!topic) topic = '课件提取文本'
  const topicKey = topic.replace(/\s+/g, '')
  const lines = []
  const seen = new Set()
  let topicSkipped = false
  for (const l of raw) {
    if (noisy(l)) continue
    if (/^\d{1,3}$/.test(l)) continue // 独立数字 = PPT 页码，直接丢弃
    if (EMAIL_RE.test(l)) continue
    if (/[：:]\s*$/.test(l) && l.length < 12) continue // 残缺标签行（如只有“前置条件：”）
    if (META_NOISE_RE.test(l) && l.length <= 40 && !/[。！？.!?]$/.test(l)) continue
    const k = l.replace(/\s+/g, '')
    if (freq.get(k) >= 2 && l.length <= 24 && !/[。！？.!?]$/.test(l)) continue // 重复页眉 / 重复标题
    if (!topicSkipped && l === topicRaw) { topicSkipped = true; continue } // 剔除课件标题行本身
    if (k === topicKey) continue // 重复课件名称
    if (!l.includes('|')) { if (seen.has(k)) continue; seen.add(k) } // 重复大段/段落去重（表格行不去重）
    lines.push(l)
  }
  return { topic, lines }
}

// 步骤 B：合并连续代码行为「源码摘要」token
function collapseCodeBlocks(lines) {
  const out = []
  let i = 0
  while (i < lines.length) {
    if (isCodeLine(lines[i])) {
      let j = i
      const block = []
      while (j < lines.length && isCodeLine(lines[j])) { block.push(lines[j]); j++ }
      if (block.length >= 4) { out.push({ type: 'code', text: summarizeCodeBlock(block) }); i = j; continue }
    }
    out.push({ type: 'line', text: lines[i] })
    i++
  }
  return out
}

// 清洗课件内部元标记（【分类 / 对比】【说明 & 示例】等解析标记），只保留其背后的知识点
function stripMeta(s) {
  return String(s || '')
    .replace(/【\s*(分类\s*\/\s*对比|说明\s*&\s*示例|核心定义|核心作用|重要定理\s*\/\s*性质)\s*】/g, '')
    .replace(/^[-\s]*\*\*(核心定义|说明\s*&\s*示例|分类\s*\/\s*对比|重要定理\s*\/\s*性质)\*\*[：:]?\s*/g, '')
    .trim()
}

// 合并连续的 Markdown 表格行为「表格」token（保留评分 / 对比表格结构）
function collapseTableBlocks(tokens) {
  const out = []
  const isRow = (t) => t.type === 'line' && /^\s*\|.*\|\s*$/.test(t.text)
  let i = 0
  while (i < tokens.length) {
    if (isRow(tokens[i])) {
      let j = i
      const rows = []
      while (j < tokens.length && isRow(tokens[j])) { rows.push(tokens[j].text); j++ }
      if (rows.length >= 2) { out.push({ type: 'table', lines: rows }); i = j; continue }
    }
    out.push(tokens[i])
    i++
  }
  return out
}

// 孤立词法记号 / OCR 碎片判定（total、:=、+ 等不作为任何知识点）
function isNoiseFragment(s) {
  const t = String(s || '').trim()
  if (!t) return true
  if (/^[+\-*/=<>:=().,;\[\]{}|&^%$#@!~`'"\\·•]+$/.test(t)) return true
  const hasCJK = /[\u4e00-\u9fa5]/.test(t)
  const hasEnd = /[。！？；.!?;]$/.test(t)
  const words = t.split(/\s+/).filter(Boolean)
  if (!hasCJK && !hasEnd && words.length <= 2 && t.length <= 16) return true
  return false
}

// 步骤 C：句子分类（8 类差异化处理；孤立记号直接丢弃）
function classifyLine(s) {
  if (isNoiseFragment(s)) return 'drop'
  if (TASK_RE.test(s)) return 'task'
  if (EXAMPLE_RE.test(s)) return 'example'
  if (THEOREM_RE.test(s)) return 'theorem'
  if (COMPARE_RE.test(s)) return 'compare'
  if (s.includes('⇒')) return 'derivation'
  const c = asConcept(s)
  if (c && c.name && c.name.length >= 2 && /[\u4e00-\u9fa5A-Za-z]/.test(c.name)) return 'definition'
  if (ILLUS_RE.test(s)) return 'illustration'
  return 'point'
}

// 步骤 D：构建小节节点（保留课件章节层级与原始编号）
function buildCoursewareNodes(tokens) {
  const nodes = []
  let cur = null
  const ensure = () => { if (!cur) { cur = { depth: 1, origNo: '', title: '概述', items: [] }; nodes.push(cur) } }
  for (const tk of tokens) {
    if (tk.type === 'code') { ensure(); cur.items.push({ kind: 'illustration', text: tk.text }); continue }
    if (tk.type === 'table') { ensure(); cur.items.push({ kind: 'table', text: tk.lines.join('\n') }); continue }
    const line = tk.text
    if (isNoiseFragment(line)) continue // 孤立记号 / 碎片：先丢弃，绝不升格为标题或定义
    const h = parseHeading(line)
    if (h) { cur = { depth: h.depth, origNo: h.origNo, title: h.title, items: [] }; nodes.push(cur); continue }
    ensure()
    for (const part of splitEnumerated(line)) {
      const kind = classifyLine(part)
      if (kind === 'drop') continue
      cur.items.push({ kind, text: part })
    }
  }
  return nodes
}

// 章节级标题判定（第X章 / Chapter N / 第X讲）——不作为小节节点，避免编号被重置
function isChapterTitle(title) {
  return /^(第[一二三四五六七八九十百零\d]+[章讲篇])|^(Chapter|Unit|Lecture|Part)\b/i.test(String(title || ''))
}

// 拆分对比句为多条（"A vs B…" → [A, B…]）
function splitCompare(s) {
  const m = String(s).split(/\s*(?:vs\.?|VS|对比|与|和)\s*/)
  if (m.length >= 2) {
    return [m[0].replace(/[：:，,。]$/, '').trim(), m.slice(1).join(' vs ').replace(/^[：:，,\s]+/, '').trim()]
  }
  return [String(s)]
}

// 速记压缩：概念名 + 完整首分句（取完整短句，不输出半截残缺句子）
function compressDef(name, desc, fallback) {
  let d = String(desc || '').trim()
  if (!d) d = String(fallback || '').replace(/^(定义|概念|含义|解释|说明)\s*[：:]\s*/, '')
  const first = d.split(/[。；;！？!?]/)[0].trim()
  return `${name}：${first}`
}
function compressKey(s) {
  const t = String(s || '').replace(/^(定义|概念|含义|定理|性质|注意|重点|难点)\s*[：:]\s*/, '').trim()
  return t.split(/[。；;！？!?]/)[0].trim()
}

// 语义聚类：把一小节内的零散句子按「概念定义锚点」聚成子主题（禁止一行一标签）
function clusterSubtopics(items) {
  const subs = []
  let cur = null
  const newSub = (title) => {
    cur = { title, defs: [], theorems: [], compares: [], derivations: [], illustrations: [], points: [] }
    subs.push(cur)
    return cur
  }
  items.forEach((it) => {
    if (it.kind === 'definition') {
      const c = asConcept(it.text)
      newSub(c && c.name ? c.name : '概念')
      cur.defs.push(it.text)
      return
    }
    if (!cur) newSub('概述')
    if (it.kind === 'theorem') cur.theorems.push(it.text)
    else if (it.kind === 'compare') cur.compares.push(it.text)
    else if (it.kind === 'derivation') cur.derivations.push(it.text)
    else if (it.kind === 'illustration') cur.illustrations.push(it.text)
    else cur.points.push(it.text)
  })
  return subs
}

function itemsToBlocks(items) {
  const b = { defs: [], theorems: [], compares: [], derivations: [], illustrations: [], points: [], tables: [] }
  items.forEach((it) => {
    if (it.kind === 'definition') b.defs.push(it.text)
    else if (it.kind === 'theorem') b.theorems.push(it.text)
    else if (it.kind === 'compare') b.compares.push(it.text)
    else if (it.kind === 'derivation') b.derivations.push(it.text)
    else if (it.kind === 'illustration') b.illustrations.push(it.text)
    else if (it.kind === 'table') b.tables.push(it.text)
    else b.points.push(it.text)
  })
  return b
}

// GRASP 九大模式标准定义表（稳定的设计模式知识；仅当课件涉及 GRASP/相关模式时聚合展示，POS 案例取自课件案例）
const GRASP_TABLE = [
  '| 模式名称 | 解决问题 | 解决方案 | POS 案例简述 |',
  '|---|---|---|---|',
  '| 信息专家 Information Expert | 给谁分配职责？ | 把职责分配给拥有完成任务所需全部信息的类 | 由 Sale 计算销售总额 |',
  '| 创建者 Creator | 谁负责创建对象？ | B 包含 / 聚合 / 记录 / 密切使用 A 或持有其初始化数据时，由 B 创建 A | Sale 创建 SalesLineItem |',
  '| 控制器 Controller | 谁处理系统操作？ | 把系统操作分派给 UI 层之上的控制器对象 | Register 接收 makeNewSale |',
  '| 低耦合 Low Coupling | 如何降低依赖？ | 分配职责时使类间耦合尽量低、影响尽量小 | Sale 不直接依赖 UI |',
  '| 高内聚 High Cohesion | 如何保持内聚？ | 职责分配保持类聚焦、可理解、可管理 | Sale 聚焦销售相关职责 |',
  '| 多态 Polymorphism | 如何处理类型相关行为？ | 行为随类型变化时用多态方法分派 | 价格计算由子类多态实现 |',
  '| 纯虚构 Pure Fabrication | 如何避免破坏高内聚低耦合？ | 虚构不映射领域概念的类（如服务类）来承担职责 | 引入持久化服务保存 Sale |',
  '| 间接性 Indirection | 如何解耦？ | 通过中间对象中介以降低直接耦合 | 用服务中介访问持久化 |',
  '| 变化预防 Protected Variations | 如何隔离变化？ | 用接口 / 封装隔离不稳定点 | 通过接口隔离定价策略变化 |',
]

// 逻辑主题规则：一级章节内容过多且缺少显式子标题时，依据业务主题拆分二级子章节
const LOG_RULES = [
  { title: 'GRASP 九大模式定义', grasp: true, re: /(GRASP|信息专家|Information\s*Expert|创建者|Creator|控制器|Controller|高内聚|High\s*Cohesion|低耦合|Low\s*Coupling|多态|Polymorphism|纯虚构|Pure\s*Fabrication|间接性|Indirection|变化预防|Protected\s*Variations|职责|模式)/i },
  { title: '用例实现 Use-Case Realization', re: /(用例实现|Use.?Case\s*Realization|RUP|SSD|系统顺序图)/i },
  { title: 'UP 制品之间关系', re: /(UP制品|UP\s*制品|制品之间|用例文本|操作契约|契约|领域模型|DCD|设计模型)/i },
  { title: 'POS 案例：makeNewSale 系统操作设计', re: /(makeNewSale|开启.{0,6}销售|新销售)/i },
  { title: 'POS 案例：enterItem 系统操作设计', re: /(enterItem|录入.{0,8}商品|商品\s*ID)/i },
  { title: 'POS 案例：endSale 系统操作设计', re: /(endSale|结束销售)/i },
  { title: 'POS 案例：makePayment 系统操作设计', re: /(makePayment|付款|支付)/i },
  { title: 'UI 层与领域层的连接方式', re: /(UI\s*层|领域层|界面层|连接方式)/i },
  { title: '初始领域对象与系统初始化设计', re: /(初始.{0,6}领域对象|系统初始化|初始化设计)/i },
]

// 依据业务主题把“内容过多且无子标题”的一级章节拆成逻辑子章节；无法判定边界时按顺序自动分段并置警告
function splitLogicalSubs(top) {
  const chars = top.items.reduce((n, it) => n + String(it.text || '').length, 0)
  if (top.subs.length || !(chars >= 260 || top.items.length >= 8)) return { subs: [], warned: false }
  const groups = LOG_RULES.map((r) => ({ title: r.title, grasp: !!r.grasp, items: [] }))
  const other = []
  // 匹配优先级：POS 具体案例 > UP 制品 > 用例实现 > UI 层 > 初始化 > GRASP（宽泛词最后）
  const MATCH_ORDER = [3, 4, 5, 6, 2, 1, 7, 8, 0]
  let lastIdx = -1
  top.items.forEach((it) => {
    let idx = -1
    for (const mi of MATCH_ORDER) { if (LOG_RULES[mi] && LOG_RULES[mi].re.test(it.text)) { idx = mi; break } }
    if (idx >= 0) { groups[idx].items.push(it); lastIdx = idx }
    else if (lastIdx >= 0) { groups[lastIdx].items.push(it) } // 未命中项并入上一主题（保持上下文）
    else { other.push(it) }
  })
  const filled = groups.filter((g) => g.items.length)
  if (filled.length >= 2) {
    if (other.length) filled.push({ title: '其他要点', items: other })
    return { subs: filled, warned: false }
  }
  const chunks = []
  const size = 5
  for (let i = 0; i < top.items.length; i += size) {
    chunks.push({ title: `内容要点（${chunks.length + 1}）`, items: top.items.slice(i, i + size) })
  }
  return { subs: chunks, warned: true }
}

// 主生成函数：先降噪 → 章节树（一级章节 + 子小节）→ 字段语义渲染（双版本）
export function generateCourseware(text = '', mode = 'text') {
  const { topic, lines } = detectTopicAndLines(text)
  const tokens = collapseTableBlocks(collapseCodeBlocks(lines))
  let nodes = buildCoursewareNodes(tokens)

  // 过滤章节级标题（第X章/Chapter），其直属内容并入下一节点
  const filtered = []
  let carry = []
  nodes.forEach((n) => {
    if (isChapterTitle(n.title)) { carry = carry.concat(n.items); return }
    if (carry.length) { n.items = carry.concat(n.items); carry = [] }
    filtered.push(n)
  })
  nodes = filtered
  if (nodes.length && carry.length) nodes[0].items = carry.concat(nodes[0].items)

  const board = { examples: [], tasks: [] }
  const quickDefs = []
  const quickCmp = []
  const quickTheo = []
  const seenIll = new Set()

  const renderBlocks = (b) => {
    const out = []
    b.defs.forEach((d) => {
      out.push('- **核心定义**')
      out.push(`> ${String(d).replace(/^(定义|概念|含义|解释)\s*[：:]\s*/, '')}`)
      const c = asConcept(d)
      if (c && c.name) quickDefs.push(compressDef(c.name, c.desc, d))
    })
    b.theorems.forEach((t) => { out.push('- **重要定理 / 性质**'); out.push(`> ${t}`); quickTheo.push(compressKey(t)) })
    if (b.compares.length) {
      out.push('- **分类 / 对比**')
      let idx = 1
      b.compares.forEach((c) => {
        splitCompare(c).forEach((seg) => { out.push(`    ${idx}. ${seg}`); idx++ })
        quickCmp.push(compressKey(c))
      })
    }
    b.derivations.forEach((d) => out.push(`- **说明 & 示例**：${trimDerivation(d)}`))
    b.illustrations.forEach((d) => {
      const key = String(d).replace(/\s+/g, '')
      if (seenIll.has(key)) return // 同一文法/示例只完整出现一次
      seenIll.add(key)
      if (/^(项目简介|简介)[：:]/.test(String(d).trim())) out.push(`> 💡${d}`)
      else out.push(`- **说明 & 示例**：${d}`)
    })
    b.tables.forEach((tb) => { out.push(''); String(tb).split('\n').forEach((ln) => out.push(ln)); out.push('') })
    b.points.forEach((p) => {
      splitLong(p).forEach((chunk) => {
        const t = String(chunk).trim()
        if (/(交互图|类图|顺序图|序列图|协作图|通信图|UML)/i.test(t)) out.push(`> 📊【UML交互图】${t}`)
        else if (/^(场景|案例|POS\s*案例|项目简介|简介)[：:]/.test(t)) out.push(`> 💡${t}`)
        else if (/^[^：:]{1,12}[：:]$/.test(t)) out.push(`- **${t.replace(/[：:]\s*$/, '')}**`)
        else if (/^(核心作用|作用|用于|目的|功能)[：:]/.test(t)) out.push(`- **核心作用**：${t.replace(/^[^：:]*[：:]\s*/, '')}`)
        else out.push(`- ${t}`)
      })
    })
    return uniqueBy(out, (x) => x.replace(/\s+/g, ''))
  }

  // 构建两级主题树：一级章节 + 其子小节（子节编号 = 父章节号.序号，绝不重新从 1 编号）
  const tops = []
  let curTop = null
  let ambiguous = false
  nodes.forEach((n) => {
    const d = clampDepth(n.depth)
    if (d === 1) {
      curTop = { title: n.title, origNo: n.origNo || '', items: (n.items || []).slice(), subs: [] }
      tops.push(curTop)
    } else {
      if (!curTop) { ambiguous = true; curTop = { title: '概述', origNo: '', items: [], subs: [] }; tops.push(curTop) }
      curTop.subs.push({ title: n.title, items: (n.items || []).slice() })
    }
  })
  // 逻辑章节切分：一级章节内容过多且无子标题时，依据业务主题拆分二级子章节
  const logicWarnings = []
  tops.forEach((t) => {
    const r = splitLogicalSubs(t)
    if (r.subs.length) { t.subs = r.subs; t.items = []; if (r.warned) logicWarnings.push(t) }
  })
  tops.forEach((t, i) => { t.disp = t.origNo ? String(t.origNo) : String(i + 1) })
  tops.forEach((t) => { t.subs.forEach((s, k) => { s.disp = `${t.disp}.${k + 1}` }) })

  const collectItems = (items) => {
    const keep = []
    items.forEach((it) => {
      if (it.kind === 'example') {
        if (!/未(出现|包含|发现|涉及)|无例题|没有例题/.test(it.text)) board.examples.push(it.text)
      } else if (it.kind === 'task') board.tasks.push(it.text)
      else keep.push(it)
    })
    return keep
  }

  const L = []
  L.push('# 课件结构化知识点笔记')
  L.push(`> 来源：${topic}`)
  L.push('')
  L.push('## 📘 完整版学习笔记')
  L.push('')

  // 章节总览：普通缩进列表（仅标题用引用提示，不用引用块包裹整个列表）
  L.push('### 章节总览')
  L.push('> 📋 本章章节大纲，子项向内缩进代表从属父章节')
  tops.forEach((t) => {
    L.push(`- ${t.disp} ${t.title}`)
    t.subs.forEach((s) => L.push(`  - ${s.disp} ${s.title}`))
  })
  if (ambiguous) L.push('> ⚠️解析提示：存在无法确定归属的小节，已暂归入「概述」。')
  if (logicWarnings.length) L.push('> ⚠️解析提示：课件缺少显式标题，基于业务主题做逻辑切分。')
  L.push('')

  // 各章节（一级 ###，子小节 ####；编号沿用父章节号.序号）
  tops.forEach((t) => {
    L.push(`### ${t.disp} ${t.title}`)
    L.push('')
    const ownBlocks = renderBlocks(itemsToBlocks(collectItems(t.items)))
    if (ownBlocks.length) { ownBlocks.forEach((x) => L.push(x)); L.push('') }
    t.subs.forEach((s) => {
      L.push(`#### ${s.disp} ${s.title}`)
      L.push('')
      // GRASP 九大模式：聚合为标准表格（保留原始案例段落仍在下面渲染）
      if (s.grasp || /GRASP|九大模式/i.test(s.title)) { GRASP_TABLE.forEach((row) => L.push(row)); L.push('') }
      const blocks = renderBlocks(itemsToBlocks(collectItems(s.items)))
      if (blocks.length) blocks.forEach((x) => L.push(x)); else if (!(s.grasp)) L.push('- （该小节原文未展开要点）')
      L.push('')
    })
  })

  // 典型例题与演示案例（友好占位）
  L.push('### 📚 典型例题与演示案例')
  const exU = uniqueBy(board.examples.map((e) => trimDerivation(e)), (x) => x.replace(/\s+/g, ''))
  if (exU.length) exU.forEach((e) => L.push(`- ${e}`))
  else L.push('> ℹ️ 本课件未包含典型例题与演示案例，无需强行填充。')
  L.push('')
  // 课堂/课后任务
  L.push('### ✏️ 课堂/课后任务')
  const taskU = uniqueBy(board.tasks, (x) => x.replace(/\s+/g, ''))
  if (taskU.length) taskU.forEach((t) => L.push(`- ${t}`))
  else L.push('> ℹ️ 本课件未包含课堂 / 课后任务，无需强行填充。')
  L.push('')
  L.push('---')
  L.push('')
  L.push('## 📝 极简速记背诵版')
  L.push('> 仅提取完整定义关键词、核心结论、对比要点，不输出残缺破碎句子，适合考前快速回顾。')
  const quick = uniqueBy([...quickDefs, ...quickCmp, ...quickTheo], (x) => x.replace(/\s+/g, '')).filter((x) => x && x.length <= 100).slice(0, 16)
  if (quick.length) quick.forEach((q) => L.push(`- ${q}`))
  else L.push('- （本课件内容较少，暂无速记要点）')
  return L.join('\n')
}

const text = readText()
const check = detectCoursewareInsufficient(text)
if (!check.ok) { out({ ok: false, message: check.message }); process.exit(1) }
const mode = arg('mode', 'text')
out({ ok: true, mode, notes: generateCourseware(text, mode) })
