// 知识库标签颜色（复用已有 tag 配色类，保证视觉统一）
export const TAG_COLORS = [
  { key: 'primary', cls: 'tag-primary', label: '主色' },
  { key: 'success', cls: 'tag-ok', label: '绿色' },
  { key: 'warning', cls: 'tag-warn', label: '橙色' },
  { key: 'danger', cls: 'tag-danger', label: '红色' },
  { key: 'info', cls: 'tag-info', label: '蓝色' },
]

// 根据文档 tag_colors 映射取类名；无映射时按名称稳定哈希兜底
export function tagClass(name, colors) {
  const k = colors && colors[name]
  const found = TAG_COLORS.find(c => c.key === k)
  if (found) return found.cls
  const s = String(name || '')
  let h = 0
  for (let i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) >>> 0
  return TAG_COLORS[h % TAG_COLORS.length].cls
}