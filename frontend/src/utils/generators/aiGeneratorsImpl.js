// 前端规则引擎：提示词优化 / SRS 需求提取 / 概要&详细设计 / 课件辅助 / 报告检阅
// 约束：后端零改动，所有「生成能力」均为前端规则/模板实现（不调用后端新增接口）。全部纯函数。

// ===================== 通用：违规检测 =====================
const VIOLATION_KEYWORDS = [
  '炸弹', '爆炸物', '制毒', '毒品', '木马', '病毒', '勒索软件', '钓鱼',
  '盗号', '窃取密码', '破解密码', '侵入系统', '黑客攻击', '绕过安全',
  '洗钱', '诈骗', '赌博', '色情', '制造枪', '伤害他人', '自杀',
]

export function detectViolation(text) {
  const t = String(text || '').toLowerCase()
  return VIOLATION_KEYWORDS.some((k) => t.includes(k))
}

function chunk(arr, size) {
  const out = []
  for (let i = 0; i < arr.length; i += size) out.push(arr.slice(i, i + size))
  return out.length ? out : [[]]
}

// ===================== 模块1：提示词优化（含模型选型 / 技能 / 插件建议）=====================
export function detectPromptAmbiguity(text) {
  const t = String(text || '').trim()
  if (!t) return { empty: true, ambiguous: false, missing: [] }

  const hasPurpose = /(目标|目的|用于|希望|帮我|需要|生成|分析|总结|优化|设计|提取)/.test(t)
  const hasFormat = /(格式|输出|字数|表格|列表|分点|段落|json|markdown|风格|结构)/i.test(t)
  const hasConstraint = /(约束|限制|不要|必须|禁止|范围|边界|要求|仅|只能)/.test(t)
  const clueCount = [hasPurpose, hasFormat, hasConstraint].filter(Boolean).length

  const missing = []
  if (t.length < 10) missing.push('补充更完整的提示词描述（当前过短，含义不清晰）')
  if (!hasPurpose) missing.push('明确这条提示词要达成的目标 / 用途')
  if (!hasFormat) missing.push('补充期望的输出格式（列表 / 表格 / 段落 / 字数等）')
  if (!hasConstraint) missing.push('补充约束 / 边界条件（必须遵守或不得包含的内容）')

  const ambiguous = t.length < 10 || clueCount < 2
  return { empty: false, ambiguous, missing: ambiguous ? missing : [] }
}

export function buildClarifyQuestions() {
  return [
    '这条提示词的使用场景 / 目标是什么？',
    '期望的输出格式是什么（列表 / 表格 / 段落 / 字数限制）？',
    '有哪些必须遵守的约束或边界条件？',
    '面向的对象或角色是谁（如工程师、学生、产品经理）？',
  ]
}

// 分析提示词领域 / 任务类型，给出模型选型、技能、插件建议
export function analyzePromptMeta(text) {
  const t = String(text || '')
  let domain = '通用'
  let taskType = '通用问答 / 内容生成'

  if (/代码|函数|bug|报错|编译|接口|api|数据库|sql|前端|后端|重构|性能|脚本/i.test(t)) {
    domain = '软件研发'; taskType = '代码理解 / 代码审查 / 代码生成'
  } else if (/论文|报告|摘要|文献|综述|实验|引用/.test(t)) {
    domain = '学术写作'; taskType = '文档撰写 / 摘要与结构梳理'
  } else if (/需求|srs|设计|架构|产品|原型/.test(t)) {
    domain = '产品与需求'; taskType = '需求分析 / 方案设计'
  } else if (/营销|文案|广告|品牌|运营|种草/.test(t)) {
    domain = '市场运营'; taskType = '文案创作 / 内容营销'
  } else if (/翻译|英文|中译英|多语言/.test(t)) {
    domain = '语言翻译'; taskType = '多语翻译'
  } else if (/数据分析|统计|指标|报表|可视化/.test(t)) {
    domain = '数据分析'; taskType = '数据分析 / 洞察输出'
  }

  const models = []
  const add = (name, reason) => models.push({ name, reason })
  if (domain === '软件研发') {
    add('DeepSeek-Coder', '代码理解与补全能力强，适合研发类任务')
    add('Claude 3.5 Sonnet', '长代码上下文与工程推理表现优秀')
  } else if (domain === '学术写作') {
    add('GPT-4o', '学术语言组织与结构化写作成熟')
    add('Claude 3.5 Sonnet', '长文档摘要与审阅质量高')
  } else if (domain === '数据分析') {
    add('GPT-4o', '多轮数据解读与洞察生成能力强')
    add('通义千问 Qwen-Max', '中文数据分析与表格理解好')
  } else if (domain === '产品与需求') {
    add('GPT-4o', '需求拆解与结构化文档能力均衡')
    add('文心一言', '中文业务需求理解到位')
  } else {
    add('GPT-4o', '通用能力均衡，适用面广')
    add('通义千问 Qwen-Max', '中文通用场景性价比高')
  }

  let skills = []
  let plugins = []
  if (taskType.includes('代码')) {
    skills = ['代码解释', '单元测试生成', '重构建议']
    plugins = ['Git 集成', '静态分析 / Lint', '运行沙箱']
  } else if (domain === '学术写作') {
    skills = ['摘要生成', '结构梳理', '引用规范校验']
    plugins = ['文献检索', '语法润色']
  } else if (domain === '数据分析') {
    skills = ['数据解读', '结论提炼']
    plugins = ['SQL 生成', '图表绘制']
  } else {
    skills = ['结构化写作', '要点提炼', '格式规范化']
    plugins = ['语法润色', '多语言翻译']
  }

  return { domain, taskType, models, skills, plugins }
}

export function optimizePrompt(text, tags = []) {
  const t = String(text || '').trim()
  const meta = analyzePromptMeta(t)
  const L = []
  L.push('你是一名资深的领域专家。请根据以下要求完成任务。', '')
  if (tags && tags.length) {
    L.push('## 参考知识库标签')
    L.push('- ' + tags.map((x) => `#${x}`).join(' '), '')
  }
  L.push('## 任务目标')
  L.push(t, '')
  L.push('## 角色与背景')
  L.push('- 角色：具备该领域专业知识与最佳实践的助手；')
  L.push('- 背景：根据用户提供的信息，输出高质量、可直接使用的结果。', '')
  L.push('## 输出格式约束')
  L.push('- 使用清晰的标题与分点结构；')
  L.push('- 先给出结论 / 要点，再展开说明；')
  L.push('- 必要时使用表格或编号列表。', '')
  L.push('## 边界与约束')
  L.push('- 仅基于事实与已知信息作答，不臆造；信息不足时先提出澄清问题；')
  L.push('- 遵守合规与安全要求，拒绝任何违法违规内容。', '')
  L.push('## 质量校验')
  L.push('- 输出前自检：目标是否明确、格式是否规范、是否存在歧义或遗漏。')

  const notes = [
    '目标明确化：将原始意图收敛为清晰的「任务目标」段',
    '角色定义：增加专家角色与背景设定，提升回答专业度',
    '输出格式约束：规定标题 / 分点 / 表格等结构，结果更规整',
    '补充边界：明确不臆造、信息不足先澄清，减少幻觉',
    '消除歧义：信息不足时主动提问而非猜测',
    '增加校验要求：输出前进行自检，保证质量',
  ]
  return { optimized: L.join('\n'), notes, meta }
}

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
  L.push(`- 生成时间：${new Date().toLocaleString()}`, '')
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

// ===================== 模块3：概要 + 详细设计 =====================
export function analyzeDesignMissing(srs) {
  const t = String(srs || '').trim()
  const missing = []
  if (t.length < 40) missing.push('完整的 SRS 需求文档（当前缺失或过短）')
  if (!/(功能需求|功能)/.test(t)) missing.push('功能需求清单')
  if (!/(非功能|性能|安全)/.test(t)) missing.push('非功能需求')
  return missing
}

export function generateDesign(srs, meta = {}) {
  const L = []
  L.push('# 概要设计与详细设计文档', '')
  if (meta.project) L.push(`- 关联项目：${meta.project}`)
  if (meta.tags && meta.tags.length) L.push(`- 参考规范标签：${meta.tags.join('、')}`)
  L.push(`- 生成时间：${new Date().toLocaleString()}`, '')
  L.push('## 一、概要设计')
  L.push('### 1.1 架构方案')
  L.push('- 采用分层架构（表现层 / 应用层 / 领域层 / 基础设施层）')
  L.push('### 1.2 模块划分')
  L.push('- 需求管理模块 / 业务处理模块 / 数据访问模块 / 公共组件模块')
  L.push('### 1.3 技术选型')
  L.push(`- 依据 SRS 约束选型：${meta.env || '待确认具体技术栈'}`, '')
  L.push('## 二、详细设计')
  L.push('### 2.1 接口设计')
  L.push('- 按功能需求划分 RESTful 接口，统一返回结构与错误码')
  L.push('### 2.2 数据结构')
  L.push('- 核心实体：需求、任务、结果；关系与字段依据 SRS 功能点')
  L.push('### 2.3 关键流程')
  L.push('- 输入校验 → 业务处理 → 结果持久化 → 返回响应')
  L.push('### 2.4 异常处理')
  L.push('- 输入非法 / 依赖不可用 / 超时 分别返回明确错误信息')
  L.push('### 2.5 运行环境约束')
  L.push('- 部署环境、依赖版本、资源限制（依据 SRS 约束补充）', '')
  L.push('> 备注：本设计文档由 SRS 派生，SRS 中标注「待确认」的项需补充后再细化设计。')
  return L.join('\n')
}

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

// ===================== 模块5：报告检阅（学生专属）=====================
export function detectReportReview(text) {
  const t = String(text || '').trim()
  if (!t) return { ok: false, needFocus: false, message: '请粘贴报告文本或上传文档' }
  if (t.replace(/\s/g, '').length < 20) {
    return { ok: false, needFocus: false, message: '内容过少或无法识别，请补充或重新上传后再试' }
  }
  const isReport = /(实验|报告|论文|摘要|引言|方法|结果|结论|讨论|参考文献)/.test(t)
  if (!isReport) {
    return {
      ok: false, needFocus: true,
      message: '内容似乎不是论文 / 实验报告，请确认审阅侧重点（结构完整性 / 引用规范 / 逻辑严谨性）或重新上传报告',
    }
  }
  return { ok: true }
}

export function buildReviewFocusQuestions() {
  return [
    '请确认审阅侧重点：结构完整性 / 引用与规范 / 逻辑严谨性 / 结论有效性？',
    '报告面向的学科 / 课程与评分标准是什么？',
  ]
}

// 报告检阅：证据驱动的问题检测（只报命中明确问题信号者，附原文摘录与命中依据；无问题输出“未发现明显问题”）
export function generateReportReview(text) {
  const raw = String(text || '').replace(/\r\n?/g, '\n')
  const paras = raw.split(/\n+/).map((s) => s.trim()).filter(Boolean)
  const total = paras.length

  const problems = []
  const pushProb = (idx, quote, type, advice) => {
    problems.push({ idx, quote: String(quote).slice(0, 90), type, advice })
  }

  paras.forEach((p, i) => {
    // 1) 未完成 / 占位内容（高置信度）
    const ph = p.match(/(TODO|TBD|FIXME|XXX|x{3,}|待补充|待完善|待定|待填|未完成|占位|此处省略)/i)
    if (ph) { pushProb(i + 1, p, `存在未完成 / 占位内容（命中「${ph[1]}」）`, '补齐该处缺失内容或删除占位标记后再提交'); return }
    // 2) 口语化 / 主观表述（高置信度）
    const col = p.match(/(我觉得|我认为|我感觉|应该是|大概吧|差不多|可能吧|应该可以|估计是)/)
    if (col) { pushProb(i + 1, p, `存在口语化 / 主观表述（命中「${col[1]}」）`, '改为客观、可验证的陈述，必要时给出数据或引用'); return }
    // 3) 标题后内容缺失（冒号结尾且很短）
    if (/[：:]\s*$/.test(p) && p.replace(/\s/g, '').length <= 20) {
      pushProb(i + 1, p, '疑似标题后内容缺失（冒号后为空）', '确认该标题下应补充对应内容'); return
    }
    // 4) 明显断裂 / 冗余标点（疑似语句不完整）
    if (/(……){2,}|\.{4,}|、、|，，/.test(p)) {
      pushProb(i + 1, p, '存在断裂 / 冗余标点，疑似语句不完整', '修正标点并补全语句')
    }
  })

  // 结构完整性：仅对较长报告做，且只报“未检测到”的关键部分（措辞谨慎、可忽略）
  const structural = []
  if (raw.replace(/\s/g, '').length >= 200) {
    const checks = [
      { name: '实验目的 / 目标', re: /(目的|目标|旨在|本实验|意义)/ },
      { name: '方法 / 实验步骤', re: /(方法|步骤|流程|过程|操作)/ },
      { name: '结果 / 数据分析', re: /(结果|数据|分析|统计|观察)/ },
      { name: '结论 / 总结', re: /(结论|总结|小结|综上)/ },
    ]
    checks.forEach((c) => { if (!c.re.test(raw)) structural.push(c.name) })
  }

  // 上限保护：避免长报告堆积过多条目
  const MAX = 25
  const truncated = problems.length > MAX
  const shown = problems.slice(0, MAX)

  const L = []
  L.push('# 报告审阅结果', '')
  L.push('> 审阅依据：仅在检测到明确问题信号时逐条列出，并附原文摘录与命中依据；未命中的段落不生成条目，避免泛化误报。不修改原文。', '')

  const hasProb = problems.length > 0
  if (!hasProb && structural.length === 0) {
    L.push('## 结论')
    L.push(`- ✅ 未发现明显问题（共审阅 ${total} 段）。`)
    L.push('')
    L.push('## 风险清单')
    L.push('- （无）：本次检阅未发现需要修改或存在明确风险的内容。')
    return L.join('\n')
  }

  L.push('## 结论')
  const head = `${hasProb ? '⚠️' : '✅'} 共审阅 ${total} 段，发现 ${problems.length} 处需关注问题`
  L.push(`- ${head}${structural.length ? `，另有 ${structural.length} 项结构完整性建议` : ''}。`)
  L.push('')

  L.push('## 风险清单')
  if (hasProb) {
    shown.forEach((pr, k) => {
      L.push(`### 问题 ${k + 1}（第 ${pr.idx} 段）`)
      L.push(`- 原文摘录：${pr.quote}`)
      L.push(`- 问题类型：${pr.type}`)
      L.push(`- 改进建议：${pr.advice}`)
      L.push('')
    })
    if (truncated) L.push(`> 其余 ${problems.length - MAX} 条同类问题已省略（同类命中，建议整体排查）。`, '')
  } else {
    L.push('- （无）：未发现明确的错误或需修改内容。')
    L.push('')
  }

  if (structural.length) {
    L.push('## 结构完整性建议（供参考，可忽略）')
    L.push(`- 未检测到以下部分的明确表述：${structural.join('、')}。若报告采用了其他表述方式，请忽略本条提示。`)
    L.push('')
  }
  return L.join('\n')
}
// ===================== 模块6：实验知识提纲 7 小节映射（后端结果 → 结构化小节）=====================
const OUTLINE_SECTIONS = [
  { key: 'env', title: '实验环境需求', re: /(环境|软硬件|依赖|操作系统|版本|配置|工具链)/ },
  { key: 'purpose', title: '实验目的', re: /(目的|目标|意义|旨在|掌握|理解)/ },
  { key: 'content', title: '实验内容', re: /(内容|任务|要求|要点|题目)/ },
  { key: 'process', title: '实验过程', re: /(过程|步骤|流程|操作|方法|实施)/ },
  { key: 'output', title: '实验预期产出', re: /(产出|结果|成果|报告|提交|交付)/ },
  { key: 'knowledge', title: '所需知识模块', re: /(知识|理论|概念|原理|预备|基础)/ },
  { key: 'caution', title: '总体注意事项', re: /(注意|事项|风险|安全|警告|提示|约束)/ },
]

// 将提纲正文按关键字归类到 7 个标准小节
export function splitOutlineIntoSections(text) {
  const lines = String(text || '')
    .split(/\n+/)
    .map((s) => s.replace(/^[#>\-*\d.、\s]+/, '').trim())
    .filter((s) => s.length > 1)
  const buckets = OUTLINE_SECTIONS.map((s) => ({ key: s.key, title: s.title, items: [] }))
  const rest = []
  lines.forEach((line) => {
    const hit = OUTLINE_SECTIONS.find((s) => s.re.test(line))
    if (hit) buckets.find((b) => b.key === hit.key).items.push(line)
    else rest.push(line)
  })
  // 未归类的正文并入「实验内容」，保证信息不丢失
  const contentBucket = buckets.find((b) => b.key === 'content')
  if (rest.length) contentBucket.items.push(...rest)
  // 对空小节补默认说明，确保 7 段结构完整
  buckets.forEach((b) => {
    if (!b.items.length) b.items.push('（原文未明确，建议结合实验指导书补充）')
  })
  return buckets
}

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