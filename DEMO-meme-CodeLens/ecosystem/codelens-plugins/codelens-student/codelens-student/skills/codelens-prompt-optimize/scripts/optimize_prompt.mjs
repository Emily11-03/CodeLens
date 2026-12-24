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

const text = readText()
if (!text.trim()) { out({ ok: false, error: 'empty_input', message: '请通过 --file / --text 或标准输入提供提示词文本' }); process.exit(1) }
if (detectViolation(text)) { out({ ok: false, error: 'violation', message: '输入命中违规关键词，拒绝优化' }); process.exit(2) }
const tags = arg('tags') ? arg('tags').split(',').map((s) => s.trim()).filter(Boolean) : []
const amb = detectPromptAmbiguity(text)
const r = optimizePrompt(text, tags)
out({
  ok: true,
  ambiguous: amb.ambiguous,
  missing: amb.missing,
  clarify_questions: amb.missing.length ? amb.missing : (amb.ambiguous ? buildClarifyQuestions() : []),
  optimized: r.optimized,
  notes: r.notes,
  meta: r.meta,
})
