// 统一下载工具：智能文件名 + UTF-8 文本/Markdown 下载（防止文件名/内容乱码）
export function sanitizeFileName(name) {
  return String(name || '')
    .replace(/[\\/:*?"<>|\r\n\t]/g, '_') // 去除文件系统非法字符
    .replace(/\s+/g, ' ')
    .trim()
    .slice(0, 120)
}

// 从内容中提取一个简短主题（用于文件名智能生成）
function contentTopic(content) {
  const t = String(content || '')
    .replace(/^#{1,6}\s*/gm, '')     // 去掉 markdown 标题符号
    .replace(/^[>\-*`\s]+/gm, ' ')   // 去掉列表/引用符号
    .replace(/\s+/g, ' ')
    .trim()
  return sanitizeFileName(t).slice(0, 16)
}

// 智能文件名：base（如“软件工程课件知识点”） + 内容主题，保证中文可读、无乱码
export function smartFileName(base, content, ext = 'md') {
  const b = sanitizeFileName(base) || 'document'
  const topic = contentTopic(content)
  let name = b
  if (topic && !b.includes(topic)) name = `${b}_${topic}`
  return `${sanitizeFileName(name)}.${ext}`
}

function triggerDownload(filename, content, mime) {
  const blob = new Blob([content || ''], { type: mime })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  a.remove()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}

// 下载文本 / Markdown：默认 md 格式（UTF-8 编码，避免内容乱码）
export function downloadText(filename, content, ext = 'md') {
  const mime = ext === 'txt' ? 'text/plain;charset=utf-8' : 'text/markdown;charset=utf-8'
  triggerDownload(filename, content, mime)
}
// 下载 Data URL（用于 PNG 等图片导出）
export function downloadDataUrl(filename, dataUrl) {
  const a = document.createElement('a')
  a.href = dataUrl
  a.download = filename
  document.body.appendChild(a)
  a.click()
  a.remove()
}