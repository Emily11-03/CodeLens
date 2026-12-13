// 能力边界单一数据源（N-6 / M-2 / P2-02）
// 目的：上传格式、来源类型、分享范围、取消语义、回收站语义只在此维护，
// 帮助中心 / 上传页 / 业务页 / 分享页 / 回收站 / 来源徽标统一引用，禁止在视图中复制文案。
//
// 上传存在两套口径，按场景明确区分，避免「同产品说法矛盾」：
//   口径一 项目上传：文件交后端存储，.docx/.pdf 由后端抽取正文并入审查链路（与后端 BINARY_EXTS / MAX_UPLOAD_BYTES 对齐）。
//   口径二 本地解析：6 个专项业务页在浏览器内解析（不上传后端），支持 .docx/.pptx/.pdf/文本代码，单文件更小。

// ===== 口径一：项目上传（交后端存储 / 抽取 / 审查）=====
export const MAX_UPLOAD_BYTES = 50 * 1024 * 1024

// 明确的二进制 / 不支持格式（前端提前过滤，与后端 BINARY_EXTS 对齐；.docx/.pdf 不在其中，放行由后端抽取正文）
export const REJECTED_EXTS = [
  '.png', '.jpg', '.jpeg', '.gif', '.bmp', '.ico', '.webp',
  '.gz', '.tar', '.rar', '.7z',
  '.doc', '.xls', '.xlsx', '.ppt', '.pptx',
  '.exe', '.dll', '.so', '.dylib', '.class', '.jar', '.war',
  '.mp3', '.mp4', '.wav', '.avi', '.mov', '.pyc', '.pyo', '.wasm',
]

// ===== 口径二：本地解析（6 个专项业务页浏览器内解析，不上传后端）=====
export const LOCAL_PARSE_MAX_BYTES = 20 * 1024 * 1024
export const LOCAL_PARSE_EXTS = [
  '.docx', '.pptx', '.pdf',
  '.txt', '.md', '.markdown', '.json', '.log',
  '.py', '.js', '.ts', '.jsx', '.tsx', '.java', '.c', '.cc', '.cpp', '.h', '.hpp',
  '.go', '.rs', '.rb', '.php', '.cs', '.kt', '.swift', '.sh', '.sql', '.html', '.css', '.xml', '.yml', '.yaml',
]
export const LOCAL_PARSE_ACCEPT = LOCAL_PARSE_EXTS.join(',')

// 来源类型单一文案表（供 GenerationSourceBadge 与帮助中心共用）
export const SOURCE_META = {
  'local-rule': {
    variant: 'local',
    icon: 'cpu',
    text: '本地规则引擎生成 · 非模型推理（结果由前端规则/模板产出，仅供演示参考）',
  },
  'backend-task': {
    variant: 'backend',
    icon: 'server',
    text: '生成来源：后端专项任务流水线（真实平台模式）',
  },
  degrade: {
    variant: 'backend',
    icon: 'server',
    text: '生成来源：后端专项任务流水线（演示默认降级模拟模式）',
  },
}

// 来源缺失时的兜底：降级模拟，绝不兜底为「真实平台」（P2-4）
export const SOURCE_FALLBACK = 'degrade'

export const CAPABILITY = {
  // 口径一：项目上传（交后端抽取/审查）
  upload: {
    hint: '支持多文件 · 支持 .zip / 多个 .zip 自动解压审查（压缩包内 .docx/.pdf 同样自动抽取正文）· 支持 .docx/.pdf（后端抽取正文后作为审查材料）· 单文件 ≤ 50MB · 其它二进制与超大文件自动过滤',
    faq: '单文件 ≤ 50MB；支持文本/代码、.zip（可多个，包内 .docx/.pdf 一并抽取正文）与 .docx/.pdf（上传后由后端抽取正文作为审查材料）；图片、音视频、可执行文件及未支持格式会被拒绝。',
  },
  // 口径二：本地解析（专项业务页浏览器内解析，不上传后端）
  localParse: {
    hint: '本地解析：支持 .docx / .pptx / .pdf / 文本与代码文件，单文件 ≤ 20MB；全部在浏览器内解析，不上传后端。',
    faq: '专项业务页（实验提纲 / 会议纪要 / 思维笔记等）在浏览器内本地解析文档，支持 .docx / .pptx / .pdf / 文本代码，单文件 ≤ 20MB，不会上传到后端。',
  },
  share: {
    banner: '只读分享报告 · 该页面仅供查看，不提供操作。链接由服务端签发，默认 72 小时有效（可自定义 1~720 小时），发起者可随时撤销；访问者需能访问同一后端服务。',
    faq: '分享链接由服务端签发，默认 72 小时有效（可在报告页自定义时长）、可随时撤销；凭链接可在其他浏览器/设备只读查看（需能访问同一后端服务），并记录访问次数。',
  },
  recycle: {
    notice: '这里展示已归档的审查任务，可一键恢复到任务列表。「彻底删除」会连同任务、报告、证据、通知与分享令牌一并清除，且不可恢复，请谨慎操作。',
  },
  cancel: {
    faq: '不会。取消采用强一致语义：取消成功后不再新增任何结论/证据/报告，任务终态为「已取消」，并会写入一条服务端通知。',
  },
  identity: {
    faq: '身份仅决定导航与推荐模板的差异化展示，数据在本地 Demo 中暂不隔离（多用户隔离为未来规划）。',
  },
}