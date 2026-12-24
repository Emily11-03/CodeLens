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

const text = readText()
const check = detectReportReview(text)
if (!check.ok) {
  out({ ok: false, need_focus: check.needFocus, message: check.message, focus_questions: check.needFocus ? buildReviewFocusQuestions() : [] })
  process.exit(check.needFocus ? 3 : 1)
}
out({ ok: true, report: generateReportReview(text) })
