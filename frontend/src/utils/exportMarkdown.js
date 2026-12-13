// Markdown 导出工具（纯前端生成 Blob 下载，不新增后端接口）
function download(filename, content) {
  const blob = new Blob([content], { type: 'text/markdown;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  a.remove()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}

function shortId(id) {
  return id ? String(id).slice(0, 8) : 'export'
}

// 导出九段式审查报告为 Markdown
export function exportReportMarkdown(report, taskId) {
  if (!report) return
  const L = []
  L.push(`# 审查报告（${shortId(taskId)}）`, '')
  L.push('## 1. 任务摘要', report.summary || '', '')
  L.push('## 2. 分析范围', report.scope || '', '')
  L.push('## 3. 总体结论', report.overall_conclusion || '', '')
  L.push('## 4. 问题清单', '')
  ;(report.findings || []).forEach((f, i) => {
    const tag = f.is_assumption ? ' · 待确认假设' : ' · 已核验'
    L.push(`### ${i + 1}. ${f.title} [${f.severity}${tag}]`)
    if (f.category) L.push(`- 类别：${f.category}`)
    L.push(`- 描述：${f.description || ''}`)
    if (f.impact) L.push(`- 影响：${f.impact}`)
    if (f.suggestion) L.push(`- 建议：${f.suggestion}`)
    if (f.evidence) {
      L.push(`- 证据：${f.evidence.file_path}:${f.evidence.line_start}-${f.evidence.line_end}（evidence_id=${f.evidence.id}）`)
    }
    L.push('')
  })
  L.push('## 5. 证据详情')
  ;(report.evidences || []).forEach(e => {
    L.push(`- ${e.file_path}:${e.line_start}-${e.line_end} → ${e.check_passed ? 'PASSED' : 'FAILED'}`)
  })
  L.push('', '## 6. 需求映射')
  ;(report.requirement_mapping || []).forEach(rm => L.push(`- [${rm.status}] ${rm.requirement}`))
  L.push('', '## 7. 待确认事项')
  ;(report.pending_items || []).forEach(p => L.push(`- ${p.title}：${p.reason}`))
  L.push('', '## 8. 执行记录', '```', report.execution_log || '无', '```')
  L.push('', '## 9. 免责声明', report.disclaimer || '')
  download(`report_${shortId(taskId)}.md`, L.join('\n'))
}

// 导出代码思维流程笔记
export function exportNoteMarkdown(note, taskId) {
  if (!note) return
  const L = ['# 代码思维流程笔记', '']
  L.push('## 笔记正文', note.content || '（无内容）', '')
  L.push('## 知识提纲')
  ;(note.outline || []).forEach((o, i) => L.push(`${i + 1}. ${o}`))
  L.push('', '## 证据引用')
  ;(note.evidence_refs || []).forEach(e => {
    L.push(`- ${e.file_path}:${e.line_start}-${e.line_end}（evidence_id=${e.evidence_id}）${e.pending ? ' · 待确认' : ''}`)
  })
  download(`mind_note_${shortId(taskId)}.md`, L.join('\n'))
}

// 导出实验文档知识提纲
export function exportOutlineMarkdown(outline, taskId) {
  if (!outline) return
  const L = ['# 实验文档知识提纲', '']
  L.push('## 提纲正文', outline.outline_content || '（无内容）', '')
  L.push('## 知识点清单')
  ;(outline.knowledge_points || []).forEach((p, i) => L.push(`- ${p.point || p}`))
  L.push('', '## 证据引用')
  ;(outline.evidence_refs || []).forEach(e => {
    L.push(`- ${e.file_path}:${e.line_start}-${e.line_end}（evidence_id=${e.evidence_id}）${e.pending ? ' · 待确认' : ''}`)
  })
  download(`exp_outline_${shortId(taskId)}.md`, L.join('\n'))
}
// 通用导出：任意 Markdown 文本内容下载（用于提示词优化 / SRS / 设计文档等前端生成内容）
export function exportTextMarkdown(filename, content) {
  download(filename || 'export.md', content || '')
}