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
  L.push(`- 生成时间：${meta.now || new Date().toLocaleString()}`, '')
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

const text = readText()
if (!text.trim()) { out({ ok: false, error: 'empty_input', message: '请提供 SRS 需求文档文本' }); process.exit(1) }
const tags = arg('tags') ? arg('tags').split(',').map((s) => s.trim()).filter(Boolean) : []
const missing = analyzeDesignMissing(text)
const design = generateDesign(text, { project: arg('project'), tags, env: arg('env'), now: arg('now') || undefined })
out({ ok: true, missing, design })
