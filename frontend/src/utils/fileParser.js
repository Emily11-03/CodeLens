// 统一文件解析工具：.docx / .pptx / .pdf / 纯文本 / 源码 → 纯文本内容
// 约束：全部在前端浏览器内解析，不上传后端、不改任何后端接口。
// 依赖：mammoth（docx）、jszip（pptx）、pdfjs-dist（pdf）——均按需动态加载（P2-7），避免首屏拉取重型库。
import pdfWorkerUrl from 'pdfjs-dist/build/pdf.worker.min.mjs?url'
// P2-02：本地解析口径单一数据源（限额 / 扩展名）统一引用 capabilities.js，杜绝与项目上传口径分叉
import { LOCAL_PARSE_MAX_BYTES, LOCAL_PARSE_ACCEPT } from '../config/capabilities'

// pdfjs 懒加载单例：仅在真正解析 PDF 时加载库与 worker
let pdfjsPromise = null
async function getPdfJs() {
  if (!pdfjsPromise) {
    pdfjsPromise = import('pdfjs-dist').then((mod) => {
      const lib = mod.default || mod
      lib.GlobalWorkerOptions.workerSrc = pdfWorkerUrl
      return lib
    })
  }
  return pdfjsPromise
}

// 允许上传的扩展名（用于 input accept 与校验）——来源：capabilities 本地解析口径
export const SUPPORTED_ACCEPT = LOCAL_PARSE_ACCEPT

// 纯文本 / 源码类扩展名（直接读取文本）
const TEXT_EXT =
  /\.(txt|md|markdown|json|log|text|csv|py|js|ts|jsx|tsx|java|c|cc|cpp|h|hpp|go|rs|rb|php|cs|kt|swift|sh|sql|html|css|xml|yml|yaml)$/i

// 单文件大小上限（来源：capabilities 本地解析口径）
export const MAX_FILE_SIZE = LOCAL_PARSE_MAX_BYTES

// 校验文件是否被支持，返回 { ok, reason }
export function checkFileSupported(file) {
  if (!file) return { ok: false, reason: '未选择文件' }
  const name = String(file.name || '').toLowerCase()
  const isDocBinary = /\.(docx|pptx)$/i.test(name)
  const isPdf = /\.pdf$/i.test(name)
  const isText = TEXT_EXT.test(name)
  if (!isDocBinary && !isPdf && !isText) {
    return { ok: false, reason: '暂不支持该格式，请上传 .docx / .pptx / .pdf / 文本或代码文件' }
  }
  const maxMb = Math.round(LOCAL_PARSE_MAX_BYTES / (1024 * 1024))
  if (file.size > MAX_FILE_SIZE) {
    return { ok: false, reason: `文件超过 ${maxMb}MB，请压缩或截取后再上传` }
  }
  return { ok: true }
}

// 统一入口：根据扩展名分派解析，返回纯文本
export async function extractFileText(file) {
  const check = checkFileSupported(file)
  if (!check.ok) throw new Error(check.reason)
  const name = String(file.name || '').toLowerCase()
  if (name.endsWith('.docx')) return extractDocx(file)
  if (name.endsWith('.pptx')) return extractPptx(file)
  if (name.endsWith('.pdf')) return extractPdf(file)
  // 纯文本 / 源码
  return await file.text()
}

// 解析 .docx → 纯文本（保留段落换行）
async function extractDocx(file) {
  const { default: mammoth } = await import('mammoth')
  const arrayBuffer = await file.arrayBuffer()
  let result
  try {
    result = await mammoth.extractRawText({ arrayBuffer })
  } catch (e) {
    throw new Error('Word 文档解析失败（可能是加密或损坏的文件），请改用粘贴文本')
  }
  return String(result.value || '').replace(/\n{3,}/g, '\n\n').trim()
}

// 解析 .pptx → 纯文本（按 slide 顺序提取每页文字）
async function extractPptx(file) {
  const { default: JSZip } = await import('jszip')
  const arrayBuffer = await file.arrayBuffer()
  let zip
  try {
    zip = await JSZip.loadAsync(arrayBuffer)
  } catch (e) {
    throw new Error('PPT 文档解析失败（可能是加密或损坏的文件），请改用粘贴文本')
  }
  const slideFiles = Object.keys(zip.files)
    .filter((n) => /^ppt\/slides\/slide\d+\.xml$/.test(n))
    .sort((a, b) => {
      const na = Number((a.match(/slide(\d+)\.xml/) || [])[1] || 0)
      const nb = Number((b.match(/slide(\d+)\.xml/) || [])[1] || 0)
      return na - nb
    })
  if (!slideFiles.length) return ''
  const slides = []
  for (const name of slideFiles) {
    const xml = await zip.file(name).async('string')
    const texts = [...xml.matchAll(/<a:t>([\s\S]*?)<\/a:t>/g)].map((m) => decodeXml(m[1]))
    if (texts.length) slides.push(texts.join(' '))
  }
  return slides.join('\n\n').trim()
}

// 解析 .pdf → 纯文本（逐页抽取文本层；扫描版需先 OCR）
async function extractPdf(file) {
  const pdfjsLib = await getPdfJs()
  const arrayBuffer = await file.arrayBuffer()
  try {
    const pdf = await pdfjsLib.getDocument({ data: arrayBuffer }).promise
    const pages = []
    for (let i = 1; i <= pdf.numPages; i++) {
      const page = await pdf.getPage(i)
      const content = await page.getTextContent()
      const line = content.items.map((it) => it.str).join(' ')
      if (line.trim()) pages.push(line)
    }
    const text = pages.join('\n\n').trim()
    if (!text) throw new Error('未提取到文本层（可能为扫描版 PDF），请先 OCR 或转为文本')
    return text
  } catch (e) {
    throw new Error(e.message || 'PDF 解析失败，请转为文本后再上传')
  }
}

// 简单 XML 实体解码
function decodeXml(s) {
  return String(s || '')
    .replace(/&amp;/g, '&')
    .replace(/&lt;/g, '<')
    .replace(/&gt;/g, '>')
    .replace(/&quot;/g, '"')
    .replace(/&apos;/g, "'")
    .replace(/&#(\d+);/g, (_, d) => String.fromCharCode(Number(d)))
}