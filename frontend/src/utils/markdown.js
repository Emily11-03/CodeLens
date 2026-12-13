// 轻量 Markdown 渲染（支持：标题 / 无序列表 / 有序列表 / 引用块 / 代码块 / 表格 / 加粗 / 行内代码 / 段落）
// 安全策略：先对全文做 HTML 转义，再注入受控标签，避免 XSS
export function renderMarkdown(md) {
  const esc = (s) => String(s)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')

  const inline = (s) => s
    .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
    .replace(/`([^`]+)`/g, '<code>$1</code>')

  const lines = String(md || '').split(/\r?\n/)
  let html = ''
  let inCode = false
  let inUl = false
  let inOl = false
  let inQuote = false
  const codeBuf = []

  const closeAll = () => {
    if (inUl) { html += '</ul>'; inUl = false }
    if (inOl) { html += '</ol>'; inOl = false }
    if (inQuote) { html += '</blockquote>'; inQuote = false }
  }
  const isTableRow = (s) => /^\s*\|.*\|\s*$/.test(s)
  const isSep = (s) => /^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)+\|?\s*$/.test(s)
  const splitRow = (s) => String(s).trim().replace(/^\|/, '').replace(/\|$/, '').split('|').map((c) => c.trim())

  for (let i = 0; i < lines.length; i++) {
    const raw = lines[i]
    if (/^```/.test(raw.trim())) {
      if (inCode) { html += `<pre class="md-pre">${esc(codeBuf.join('\n'))}</pre>`; codeBuf.length = 0; inCode = false }
      else { closeAll(); inCode = true }
      continue
    }
    if (inCode) { codeBuf.push(raw); continue }
    if (/^\s*$/.test(raw)) { closeAll(); continue }

    // 表格：表头行 + 分隔行
    if (isTableRow(raw) && i + 1 < lines.length && isSep(lines[i + 1])) {
      closeAll()
      const header = splitRow(raw)
      const rows = []
      let j = i + 2
      while (j < lines.length && isTableRow(lines[j])) { rows.push(splitRow(lines[j])); j++ }
      html += '<div class="md-table-wrap"><table class="md-table"><thead><tr>'
      header.forEach((h) => { html += `<th>${inline(esc(h))}</th>` })
      html += '</tr></thead><tbody>'
      rows.forEach((r) => {
        html += '<tr>'
        header.forEach((_, ci) => { html += `<td>${inline(esc(r[ci] || ''))}</td>` })
        html += '</tr>'
      })
      html += '</tbody></table></div>'
      i = j - 1
      continue
    }

    let m = raw.match(/^(#{1,6})\s+(.*)$/)
    if (m) { closeAll(); const level = m[1].length; html += `<h${level} class="md-h">${inline(esc(m[2]))}</h${level}>`; continue }

    m = raw.match(/^\s*>\s?(.*)$/)
    if (m) {
      if (inUl) { html += '</ul>'; inUl = false }
      if (inOl) { html += '</ol>'; inOl = false }
      if (!inQuote) { html += '<blockquote class="md-quote">'; inQuote = true }
      html += `<p class="md-quote-p">${inline(esc(m[1]))}</p>`
      continue
    }

    m = raw.match(/^\s*[-*]\s+(.*)$/)
    if (m) {
      if (inOl) { html += '</ol>'; inOl = false }
      if (inQuote) { html += '</blockquote>'; inQuote = false }
      if (!inUl) { html += '<ul class="md-ul">'; inUl = true }
      html += `<li>${inline(esc(m[1]))}</li>`
      continue
    }

    m = raw.match(/^\s*\d+[.)]\s+(.*)$/)
    if (m) {
      if (inUl) { html += '</ul>'; inUl = false }
      if (inQuote) { html += '</blockquote>'; inQuote = false }
      if (!inOl) { html += '<ol class="md-ol">'; inOl = true }
      html += `<li>${inline(esc(m[1]))}</li>`
      continue
    }

    closeAll()
    html += `<p class="md-p">${inline(esc(raw))}</p>`
  }

  if (inCode && codeBuf.length) html += `<pre class="md-pre">${esc(codeBuf.join('\n'))}</pre>`
  closeAll()
  return html || '<p class="md-p text-faint">（无内容）</p>'
}