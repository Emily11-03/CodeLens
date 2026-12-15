<template>
  <!-- P1-6：加载失败进入独立错误态，禁止伪造业务对象继续渲染 -->
  <div v-if="loadError" class="card load-error">
    <EmptyState icon="⚠️" title="报告加载失败" :desc="loadError" />
    <div class="load-error-actions">
      <button class="btn btn-primary" @click="loadReport">重新加载</button>
    </div>
  </div>
  <div v-else-if="report">
    <!-- 只读分享提示 -->
    <div v-if="readonly" class="card readonly-banner">
      {{ shareBanner }}
    </div>
    <!-- 报告头 + 操作按钮 -->
    <div class="card">
      <div class="flex-between">
        <div>
          <div class="card-title"><span class="title-bar"></span>审查报告</div>
          <div class="text-faint">生成时间：{{ formatTime(report.created_at) }}</div>
        </div>
        <div v-if="!readonly" class="report-actions">
          <button class="btn btn-secondary btn-sm" @click="$router.push(`/tasks/${taskId}/run`)">
            ← 返回任务运行页
          </button>
          <button class="btn btn-primary btn-sm" :class="{ 'is-loading': exporting }" :disabled="exporting" @click="onExportMarkdown">
            <span v-if="exporting" class="btn-spinner"></span>{{ exporting ? '导出中…' : '导出报告 (Markdown)' }}
          </button>
          <details class="more-menu">
            <summary class="btn btn-secondary btn-sm">更多操作 ▾</summary>
            <div class="more-list">
              <a class="more-item" :href="exportUrl" download>导出 JSON</a>
              <button class="more-item" @click="onExportWord">导出 Word (.doc)</button>
              <button class="more-item" @click="onPrint">打印 / 另存为 PDF</button>
              <button class="more-item" @click="onCopyShare">复制分享链接（{{ shareHours }} 小时）</button>
              <button class="more-item" @click="onShowShareInfo">查看分享状态</button>
              <div class="more-item share-hours-row">
                <span>分享有效期</span>
                <input
                  type="number"
                  class="share-hours-input"
                  min="1"
                  max="720"
                  step="1"
                  v-model.number="shareHours"
                  title="可设置 1~720 小时"
                />
                <span class="text-faint">小时</span>
              </div>
              <button class="more-item" @click="onRevokeShare">撤销分享链接</button>
              <button class="more-item" @click="$router.push(`/tasks/${taskId}/compare`)">报告对比</button>
              <button class="more-item" @click="loadMetrics">查看指标</button>
              <button class="more-item" @click="loadDiff">跨版本 Diff</button>
            </div>
          </details>
        </div>
      </div>
    </div>

    <!-- N-4：分享状态（访问次数 / 剩余有效期） -->
    <div v-if="!readonly && shareInfo.active" class="card share-info">
      <span class="tag tag-ok">分享中</span>
      <span>已访问 {{ shareInfo.access_count }} 次</span>
      <span>剩余 {{ remainingHours }} 小时</span>
      <span v-if="shareInfo.expires_at" class="text-faint">到期 {{ formatTime(shareInfo.expires_at) }}</span>
      <button class="btn btn-secondary btn-sm" @click="onRevokeShare">撤销</button>
    </div>

    <!-- N-01：分享链接管理（多链接，可按链接撤销） -->
    <div v-if="!readonly && shareLinks.length" class="card">
      <div class="card-title"><span class="title-bar"></span>分享链接管理</div>
      <div v-for="s in shareLinks" :key="s.id" class="share-link-row">
        <span class="tag" :class="s.active ? 'tag-ok' : (s.revoked ? 'tag-muted' : 'tag-warn')">
          {{ s.active ? '有效' : (s.revoked ? '已撤销' : '已过期') }}
        </span>
        <span class="text-faint">创建 {{ formatTime(s.created_at) }}</span>
        <span class="text-faint">到期 {{ formatTime(s.expires_at) }}</span>
        <span class="text-faint">访问 {{ s.access_count }} 次</span>
        <button v-if="s.active" class="btn btn-secondary btn-sm" @click="onRevokeShareById(s.id)">撤销此链接</button>
      </div>
    </div>

    <!-- 报告目录（V-02/P2-6）：覆盖九段+关键区块，同源跳转 -->
    <div class="card toc-card">
      <span class="toc-label">报告目录</span>
      <button class="toc-btn" @click="scrollTo('sec-overview')">统计总览</button>
      <button class="toc-btn" @click="scrollTo('sec-metrics')">三个指标</button>
      <button class="toc-btn" @click="scrollTo('sec-summary')">任务摘要</button>
      <button class="toc-btn" @click="scrollTo('sec-scope')">分析范围</button>
      <button class="toc-btn" @click="scrollTo('sec-conclusion')">总体结论</button>
      <button class="toc-btn" @click="scrollTo('sec-findings')">问题清单</button>
      <button class="toc-btn" @click="scrollTo('sec-evidence')">证据详情</button>
      <button class="toc-btn" @click="scrollTo('sec-requirements')">需求映射</button>
      <button class="toc-btn" @click="scrollTo('sec-pending')">待确认</button>
      <button class="toc-btn" @click="scrollTo('sec-log')">执行记录</button>
      <button class="toc-btn" @click="scrollTo('sec-disclaimer')">免责声明</button>
      <button class="toc-btn" @click="scrollTo('sec-diff')">跨版本 Diff</button>
    </div>

    <!-- 任务4：统计总览卡片（核验通过数量 / 假设待确认数量 / 待确认条目数量） -->
    <div class="card overview-card" id="sec-overview">
      <div class="card-title"><span class="title-bar"></span>统计总览</div>
      <div class="overview-grid">
        <div class="ov-item ov-ok">
          <div class="ov-val">{{ passedCount }}</div>
          <div class="ov-label">核验通过</div>
        </div>
        <div class="ov-item ov-warn">
          <div class="ov-val">{{ assumptionCount }}</div>
          <div class="ov-label">假设待确认</div>
        </div>
        <div class="ov-item ov-pending">
          <div class="ov-val">{{ report.pending_items.length }}</div>
          <div class="ov-label">待确认条目</div>
        </div>
        <div class="ov-item ov-total">
          <div class="ov-val">{{ report.findings.length }}</div>
          <div class="ov-label">问题总数</div>
        </div>
      </div>
    </div>

    <!-- 指标卡片（PPT第14页三个指标） -->
    <div class="card" id="sec-metrics" v-if="metrics">
      <div class="card-title"><span class="title-bar"></span>三个指标</div>
      <div class="metrics-grid">
        <div class="metric-card">
          <div class="metric-label">证据可定位率</div>
          <div class="metric-val">{{ (metrics.evidence_locatable_rate * 100).toFixed(1) }}%</div>
          <div class="text-faint">{{ metrics.evidence_passed }}/{{ metrics.evidence_total }}</div>
        </div>
        <div class="metric-card">
          <div class="metric-label">结论可复现率</div>
          <div class="metric-val">
            {{ metrics.reproducibility_rate !== null
              ? (metrics.reproducibility_rate * 100).toFixed(1) + '%' : '—' }}
          </div>
          <div class="text-faint">
            {{ metrics.reproducibility_rate !== null
              ? `${metrics.reproducibility_overlap}/${metrics.reproducibility_base} 与同类型上次比对`
              : '无同类型历史任务' }}
          </div>
        </div>
        <div class="metric-card">
          <div class="metric-label">误报抑制率</div>
          <div class="metric-val">
            {{ metrics.false_positive_suppression !== null
              ? (metrics.false_positive_suppression * 100).toFixed(1) + '%' : '不适用' }}
          </div>
          <div class="text-faint">
            {{ metrics.false_positive_suppression !== null
              ? `有效${metrics.valid_findings} / 原始${metrics.raw_alerts}`
              : '未触发扫描，指标不适用' }}
          </div>
        </div>
      </div>
      <div style="margin-top:10px">
        <GenerationSourceBadge :source="metrics && metrics._source ? metrics._source : SOURCE_FALLBACK" />
      </div>
    </div>

    <!-- 跨版本 diff -->
    <div class="card" id="sec-diff" v-if="diff">
      <div class="card-title"><span class="title-bar"></span>跨版本 Diff（结论回归）</div>
      <div class="diff-summary">
        <span class="tag tag-ok">仍存在 {{ diff.summary.persisted }}</span>
        <span class="tag tag-danger">已消失 {{ diff.summary.disappeared }}</span>
        <span class="tag tag-warn">新增 {{ diff.summary.added }}</span>
      </div>
      <div v-if="diff.added.length" class="diff-section">
        <div class="text-sub" style="margin:8px 0">新增问题</div>
        <div v-for="f in diff.added" :key="f.id" class="diff-item added">+ {{ f.title }} [{{ f.severity }}]</div>
      </div>
      <div v-if="diff.disappeared.length" class="diff-section">
        <div class="text-sub" style="margin:8px 0">已消失问题</div>
        <div v-for="f in diff.disappeared" :key="f.id" class="diff-item disappeared">- {{ f.title }} [{{ f.severity }}]</div>
      </div>
      <div v-if="diff.persisted.length" class="diff-section">
        <div class="text-sub" style="margin:8px 0">仍存在</div>
        <div v-for="f in diff.persisted" :key="f.id" class="diff-item persisted">= {{ f.title }} [{{ f.severity }}]</div>
      </div>
    </div>

    <!-- 1. 任务摘要 -->
    <div class="card" id="sec-summary"><div class="card-title"><span class="title-bar"></span>1. 任务摘要</div><p class="section-text">{{ report.summary }}</p></div>
    <!-- 2. 分析范围 -->
    <div class="card" id="sec-scope"><div class="card-title"><span class="title-bar"></span>2. 分析范围</div><p class="section-text">{{ report.scope }}</p></div>
    <!-- 3. 总体结论 -->
    <div class="card" id="sec-conclusion"><div class="card-title"><span class="title-bar"></span>3. 总体结论</div><p class="section-text">{{ report.overall_conclusion }}</p></div>

    <!-- 4. 问题清单 -->
    <div class="card" id="sec-findings">
      <div class="card-title"><span class="title-bar"></span>4. 问题清单</div>
      <HintSpot hint-key="report:evidence" text="✅ 核验通过 = 证据脚本校验通过，可作为正式结论；🔶 假设 = 证据不足或核验失败，仅供参考，需人工确认。" />
      <div v-if="report.findings.length === 0">
        <EmptyState icon="✅" title="未发现问题" desc="本次审查未产生任何正式结论或假设" />
      </div>
      <div v-for="f in report.findings" :key="f.id" class="finding" :class="{ assumption: f.is_assumption }">
        <div class="finding-head">
          <span class="tag" :class="`tag-${sevClass(f.severity)}`">{{ f.severity }}</span>
          <span v-if="f.category" class="tag tag-info">{{ f.category }}</span>
          <!-- 任务4：Finding 状态标签 -->
          <span v-if="f.is_assumption" class="tag tag-warn">⚠️ 待确认 · 假设</span>
          <span v-else class="tag tag-ok">✅ 核验通过</span>
          <span class="tag tag-muted">置信 {{ f.confidence }}</span>
        </div>
        <div class="finding-title">{{ f.title }}</div>
        <div class="finding-desc">{{ f.description }}</div>
        <div v-if="f.impact" class="finding-field"><span class="text-sub">影响：</span>{{ f.impact }}</div>
        <div v-if="f.suggestion" class="finding-field"><span class="text-sub">建议：</span>{{ f.suggestion }}</div>

        <!-- 任务4：假设条目提示文本 -->
        <div v-if="f.is_assumption && f.evidence" class="assumption-tip">
          该结论未通过独立脚本核验，请人工复核原始材料【evidence_id：{{ f.evidence.id }}】
        </div>

        <!-- 任务4：证据默认折叠 + 一键复制按钮 -->
        <div v-if="f.evidence" class="evidence-block">
          <div class="ev-toolbar">
            <button class="btn btn-ghost btn-sm" @click="toggleEvidence(f.id)">
              {{ expandedEvidence[f.id] ? '收起证据' : '展开证据' }}
            </button>
            <button class="btn btn-secondary btn-sm" @click="copyEvidence(f.evidence)">
              📋 复制定位
            </button>
            <span v-if="copiedId === f.evidence.id" class="tag tag-ok">已复制 ✓</span>
          </div>
          <div v-if="expandedEvidence[f.id]" class="ev-body">
            <div class="ev-row"><span class="text-sub">位置</span><code>{{ f.evidence.file_path }}:{{ f.evidence.line_start }}-{{ f.evidence.line_end }}</code></div>
            <div class="ev-row"><span class="text-sub">evidence_id</span><code class="ev-hash">{{ f.evidence.id }}</code></div>
            <div class="ev-row"><span class="text-sub">指纹</span><code class="ev-hash">{{ f.evidence.snippet_hash?.slice(0, 24) }}…</code></div>
            <div class="ev-row" v-if="f.evidence.check_reason"><span class="text-sub">核验原因</span><span>{{ f.evidence.check_reason }}</span></div>
            <pre v-if="f.evidence.snippet_text" class="ev-snippet">{{ f.evidence.snippet_text }}</pre>
          </div>
        </div>
      </div>
    </div>

    <!-- 5. 证据详情 -->
    <div class="card" id="sec-evidence">
      <div class="card-title"><span class="title-bar"></span>5. 证据详情</div>
      <EmptyState v-if="report.evidences.length === 0" kind="no-result" icon="🧾" title="无证据" desc="本次报告未包含证据条目" />
      <div v-else>
        <div v-for="e in report.evidences" :key="e.id" class="ev-list-item">
          <code>{{ e.file_path }}:{{ e.line_start }}-{{ e.line_end }}</code>
          <span class="tag" :class="e.check_passed ? 'tag-ok' : 'tag-warn'">{{ e.check_passed ? 'PASSED' : 'FAILED' }}</span>
        </div>
      </div>
    </div>

    <!-- 6. 需求映射（四态） -->
    <div class="card" id="sec-requirements">
      <div class="card-title"><span class="title-bar"></span>6. 需求映射</div>
      <EmptyState v-if="report.requirement_mapping.length === 0" kind="no-result" icon="🧭" title="无需求映射" desc="本次未生成需求一致性映射" />
      <div v-else>
        <div v-for="rm in report.requirement_mapping" :key="rm.requirement" class="req-item">
          <span class="tag" :class="reqStatusClass(rm.status)">{{ reqStatusText(rm.status) }}</span>
          <span class="req-title">{{ rm.requirement }}</span>
          <span class="text-faint" v-if="rm.evidence_file">{{ rm.evidence_file }}:{{ rm.evidence_line }}</span>
          <span class="text-sub" v-if="rm.note">— {{ rm.note }}</span>
        </div>
      </div>
    </div>

    <!-- 7. 待确认事项 -->
    <div class="card" id="sec-pending">
      <div class="card-title"><span class="title-bar"></span>7. 待确认事项</div>
      <EmptyState v-if="report.pending_items.length === 0" kind="no-result" icon="✅" title="无待确认事项" desc="所有结论均已核验或无需人工确认" />
      <div v-else>
        <div v-for="p in report.pending_items" :key="p.finding_id" class="pending-item">
          <span class="tag tag-warn">待确认</span><span>{{ p.title }} — {{ p.reason }}</span>
        </div>
      </div>
    </div>

    <!-- 8. 执行记录 -->
    <div class="card" id="sec-log"><div class="card-title"><span class="title-bar"></span>8. 执行记录</div><pre class="logs">{{ report.execution_log || '无' }}</pre></div>
    <!-- 9. 免责声明 -->
    <div class="card" id="sec-disclaimer"><div class="card-title"><span class="title-bar"></span>9. 免责声明</div><p class="text-sub">{{ report.disclaimer }}</p></div>
  </div>
  <div v-else class="card">
    <SkeletonBlock variant="detail" />
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount, nextTick, watch } from 'vue'
import { useRoute } from 'vue-router'
import api from '../api'
import EmptyState from '../components/EmptyState.vue'
import HintSpot from '../components/HintSpot.vue'
import SkeletonBlock from '../components/SkeletonBlock.vue'
import GenerationSourceBadge from '../components/GenerationSourceBadge.vue'
import { useToast } from '../composables/useToast'
import { setBreadcrumb } from '../composables/useBreadcrumb'
import { setPageTitle } from '../utils/title'
import { exportReportMarkdown } from '../utils/exportMarkdown'
import { CAPABILITY, SOURCE_FALLBACK } from '../config/capabilities'
import { focusSection } from '../utils/searchNav'


const route = useRoute()
const toast = useToast()
// P1-03：以 computed 读取路由中的任务标识，配合 watch 响应同组件内跨任务跳转（避免复用组件时显示旧报告）
const taskId = computed(() => route.params.taskId || '')
const readonly = computed(() => !!route.meta.readonly)
const report = ref(null)
const loadError = ref('')
const metrics = ref(null)
const diff = ref(null)
const exportUrl = ref('')
const exporting = ref(false)
// N-4：分享有效期与访问统计
const shareBanner = CAPABILITY.share.banner
const shareHours = ref(72)
const shareInfo = ref({ active: false })
const shareLinks = ref([])
const remainingHours = computed(() => Math.ceil((shareInfo.value.remaining_seconds || 0) / 3600))

async function refreshShareInfo() {
  try {
    shareInfo.value = await api.getShareInfo(taskId.value)
    const ls = await api.listShares(taskId.value)
    shareLinks.value = ls.items || []
  } catch {
    shareInfo.value = { active: false }
    shareLinks.value = []
  }
}

function onShowShareInfo() {
  if (!shareInfo.value.active) {
    toast.info('当前没有有效分享链接')
    return
  }
  toast.info(`分享中：已访问 ${shareInfo.value.access_count} 次，剩余约 ${remainingHours.value} 小时`)
}

// 任务4：证据展开状态（默认折叠）
const expandedEvidence = ref({})
const copiedId = ref(null)

// 任务4：统计总览
const passedCount = computed(() =>
  report.value ? report.value.findings.filter(f => !f.is_assumption).length : 0
)
const assumptionCount = computed(() =>
  report.value ? report.value.findings.filter(f => f.is_assumption).length : 0
)

function toggleEvidence(fid) {
  expandedEvidence.value[fid] = !expandedEvidence.value[fid]
}

// V-02：报告目录平滑滚动（统一按稳定段落 id 定位，P2-08）
function scrollTo(id) {
  document.getElementById(id)?.scrollIntoView({ behavior: 'smooth', block: 'start' })
}

// 任务4：一键复制（文件路径+行号+evidence_id）
async function copyEvidence(ev) {
  const text = `${ev.file_path}:${ev.line_start}-${ev.line_end}  evidence_id=${ev.id}`
  try {
    await navigator.clipboard.writeText(text)
    copiedId.value = ev.id
    toast.success('已复制证据定位')
    setTimeout(() => { if (copiedId.value === ev.id) copiedId.value = null }, 2000)
  } catch {
    // clipboard 不可用时降级
    copiedId.value = ev.id
    toast.info(text)
    setTimeout(() => { if (copiedId.value === ev.id) copiedId.value = null }, 2000)
  }
}

function formatTime(s) { return s ? s.replace('T', ' ').slice(0, 19) : '-' }
function sevClass(s) {
  return { info: 'info', low: 'info', medium: 'warn', high: 'danger', critical: 'danger' }[s] || 'muted'
}
function reqStatusClass(s) {
  return { found: 'tag-ok', conflict: 'tag-danger', not_found: 'tag-warn', unknown: 'tag-muted' }[s] || 'tag-muted'
}
function reqStatusText(s) {
  return { found: '找到证据', conflict: '发现冲突', not_found: '未找到证据', unknown: '无法判断' }[s] || s
}

async function loadMetrics() {
  try { metrics.value = await api.getMetrics(taskId.value) }
  catch (e) { metrics.value = null }
}

async function loadDiff() {
  try { diff.value = await api.getDiff(taskId.value) }
  catch (e) { diff.value = null }
}

function onExportMarkdown() {
  if (exporting.value) return
  exporting.value = true
  try {
    exportReportMarkdown(report.value, taskId.value)
    setTimeout(() => {
      exporting.value = false
      toast.success('已导出 Markdown 报告')
    }, 400)
  } catch {
    exporting.value = false
    toast.error('导出失败，请重试')
  }
}

async function onCopyShare() {
  // P0-2 / N-4 / P2-07：服务端签发带令牌分享链接，有效期可自定义 1~720 小时，跨浏览器可用
  try {
    const hours = Math.min(720, Math.max(1, Math.round(Number(shareHours.value) || 72)))
    shareHours.value = hours
    const r = await api.createShare(taskId.value, hours)
    const link = window.location.origin + r.url
    try {
      await navigator.clipboard.writeText(link)
      toast.success(`只读分享链接已复制（${r.expires_hours || hours} 小时有效，可撤销）`)
    } catch {
      toast.info('分享链接：' + link)
    }
    await refreshShareInfo()
  } catch {
    toast.error('创建分享链接失败，请稍后重试')
  }
}

async function onRevokeShare() {
  try {
    await api.revokeShare(taskId.value)
    shareInfo.value = { active: false }
    toast.success('已撤销该报告的分享链接')
  } catch {
    toast.error('撤销分享链接失败')
  }
}

async function onRevokeShareById(id) {
  // N-01：按链接撤销单个分享令牌，避免误撤其他链接
  try {
    await api.revokeShareById(taskId.value, id)
    toast.success('已撤销该分享链接')
    await refreshShareInfo()
  } catch {
    toast.error('撤销分享链接失败')
  }
}

// P1-1：导出 Word（九段同源，与页面逐段一致）
function buildReportSections(r) {
  const esc = (s) => String(s == null ? '' : s).replace(/[&<>]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c]))
  const findings = (r.findings || []).map(
    (f) => `<h3>${esc(f.title)} [${esc(f.severity)}]${f.is_assumption ? '（假设·待确认）' : ''}</h3><p>${esc(f.description)}</p>`
      + (f.impact ? `<p>影响：${esc(f.impact)}</p>` : '')
      + (f.suggestion ? `<p>建议：${esc(f.suggestion)}</p>` : ''),
  ).join('') || '<p>无</p>'
  const evidences = (r.evidences || []).map(
    (e) => `<p>${esc(e.file_path)}:${e.line_start}-${e.line_end} — ${e.check_passed ? 'PASSED' : 'FAILED'}</p>`,
  ).join('') || '<p>无</p>'
  const reqs = (r.requirement_mapping || []).map(
    (m) => `<p>${esc(m.requirement)} — ${esc(m.status)}${m.note ? '：' + esc(m.note) : ''}</p>`,
  ).join('') || '<p>无</p>'
  const pendings = (r.pending_items || []).map(
    (p) => `<p>${esc(p.title)} — ${esc(p.reason)}</p>`,
  ).join('') || '<p>无</p>'
  return [
    ['1. 任务摘要', `<p>${esc(r.summary)}</p>`],
    ['2. 分析范围', `<p>${esc(r.scope)}</p>`],
    ['3. 总体结论', `<p>${esc(r.overall_conclusion)}</p>`],
    ['4. 问题清单', findings],
    ['5. 证据详情', evidences],
    ['6. 需求映射', reqs],
    ['7. 待确认事项', pendings],
    ['8. 执行记录', `<pre>${esc(r.execution_log || '无')}</pre>`],
    ['9. 免责声明', `<p>${esc(r.disclaimer)}</p>`],
  ]
}

function onExportWord() {
  if (!report.value) return
  try {
    const body = buildReportSections(report.value).map(([t, h]) => `<h2>${t}</h2>${h}`).join('')
    const html = '<html><head><meta charset="utf-8"><title>CodeLens 审查报告</title></head><body>'
      + '<h1>CodeLens 审查报告</h1>' + body + '</body></html>'
    const blob = new Blob(['\ufeff', html], { type: 'application/msword' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `审查报告-${String(taskId.value).slice(0, 8)}.doc`
    a.click()
    URL.revokeObjectURL(url)
    toast.success('已导出 Word 文档（九段完整）')
  } catch {
    toast.error('导出 Word 失败，请重试')
  }
}

// F-04：打印 / 另存为 PDF（浏览器原生）
function onPrint() {
  window.print()
}

async function loadReport() {
  // P1-6：失败即进入错误态，不构造假 report
  loadError.value = ''
  report.value = null
  try {
    if (readonly.value && route.query && route.query.t) {
      // P0-2：只读分享页凭服务端令牌加载报告
      const r = await api.getSharedReport(route.query.t)
      report.value = r.report
    } else {
      report.value = await api.getReport(taskId.value)
    }
  } catch (e) {
    report.value = null
    loadError.value = e?.response?.data?.detail || '无法加载报告，请检查后端服务后重试'
  }
}

// P1-03：命中段落定位后临时高亮，明确搜索落点（配合 prefers-reduced-motion 降级）
let highlightTimer = null
function flashHighlight(el) {
  if (!el) return
  el.classList.add('flash-highlight')
  if (highlightTimer) clearTimeout(highlightTimer)
  highlightTimer = setTimeout(() => el.classList.remove('flash-highlight'), 1800)
}

function locateAndHighlight(focus) {
  if (!focus) return
  // P2-08：按稳定段落 id 定位（focus → sec-xxx），标题文案变化也不失效
  const el = document.getElementById(focusSection(focus) || focus)
  if (el) {
    el.scrollIntoView({ behavior: 'smooth', block: 'start' })
    flashHighlight(el)
  }
}

// 按当前路由刷新整页上下文（标题 / 面包屑 / 导出地址 / 报告正文 / 分享信息 / 搜索定位）
async function applyRoute() {
  setPageTitle(readonly.value ? '分享报告' : '审查报告')
  setBreadcrumb([
    { label: '首页', to: '/' },
    { label: `任务 ${String(taskId.value).slice(0, 8)}`, to: `/tasks/${taskId.value}/run` },
    { label: readonly.value ? '分享报告' : '审查报告' },
  ])
  exportUrl.value = api.exportReportUrl(taskId.value)
  await loadReport()
  if (readonly.value) return
  await refreshShareInfo()
  // N-1：搜索结果定位到报告段落（focus=overview/findings/evidence/...）
  const focus = String(route.query.focus || '')
  if (focus) {
    await nextTick()
    setTimeout(() => locateAndHighlight(focus), 80)
  }
}

onMounted(applyRoute)

// P1-03：同一报告组件被复用于不同任务（全局搜索 / 命令面板跳转）时，路由变化需重新加载并定位，
// 否则会显示旧报告；仅在仍处于报告类路由时响应，避免离开页面时误触发。
watch(
  () => route.fullPath,
  () => {
    if (route.name !== 'report' && route.name !== 'share-report') return
    applyRoute()
  },
)

onBeforeUnmount(() => {
  if (highlightTimer) clearTimeout(highlightTimer)
})
</script>

<style scoped>
.section-text {
  color: var(--text);
  font-size: 13.5px;
}
.load-error { text-align: center; }
.load-error-actions { margin-top: 16px; }
.readonly-banner {
  background: var(--primary-soft);
  border-color: var(--primary-light);
  color: var(--primary);
  font-size: 13px;
  font-weight: 500;
}
.share-info {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
  font-size: 13px;
}
.share-link-row {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
  font-size: 13px;
  padding: 8px 0;
  border-bottom: 1px solid var(--border-soft);
}
.share-hours-row { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.share-hours-row select { max-width: 120px; }
.share-hours-input { width: 72px; padding: 4px 8px; border: 1px solid var(--border); border-radius: 6px; background: var(--card-bg); color: var(--text-primary); }
.action-wrap { flex-wrap: wrap; }
.report-actions { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.more-menu { position: relative; }
.more-menu > summary { list-style: none; cursor: pointer; }
.more-menu > summary::-webkit-details-marker { display: none; }
.more-list {
  position: absolute; right: 0; top: calc(100% + 6px); z-index: 20;
  min-width: 160px; display: flex; flex-direction: column;
  background: var(--card-bg); border: 1px solid var(--border);
  border-radius: var(--radius-sm); box-shadow: var(--shadow-raised);
  padding: 6px; gap: 2px;
}
.more-item {
  text-align: left; background: transparent; border: none; cursor: pointer;
  padding: 8px 12px; border-radius: 6px; font-size: 13px;
  color: var(--text-primary); text-decoration: none;
}
.more-item:hover { background: var(--primary-soft); color: var(--primary); }
/* 报告目录（V-02） */
.toc-card { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; padding: 14px 20px; }
.toc-label { font-size: 12px; font-weight: 600; color: var(--text-secondary); }
.toc-btn {
  background: var(--primary-soft); color: var(--primary); border: none;
  cursor: pointer; padding: 5px 12px; border-radius: 999px; font-size: 13px;
}
.toc-btn:hover { background: var(--primary-light); }
[id^="sec-"] { scroll-margin-top: 16px; }
/* 任务4：统计总览卡片 */
.overview-card {
  background: linear-gradient(135deg, var(--primary-soft), var(--card));
}
.overview-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
}
@media (max-width: 600px) {
  .overview-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}
.ov-item {
  text-align: center;
  padding: 14px;
  border-radius: var(--radius-sm);
  background: var(--card);
  border: 1px solid var(--border);
}
.ov-ok { border-color: var(--ok); }
.ov-warn { border-color: var(--warn); }
.ov-pending { border-color: var(--primary); }
.ov-total { border-color: var(--border); }
.ov-val {
  font-size: 26px;
  font-weight: 700;
  color: var(--text);
}
.ov-ok .ov-val { color: var(--ok); }
.ov-warn .ov-val { color: var(--warn); }
.ov-pending .ov-val { color: var(--primary); }
.ov-label {
  font-size: 12px;
  color: var(--text-sub);
  margin-top: 4px;
}
.metrics-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
}
@media (max-width: 600px) {
  .metrics-grid {
    grid-template-columns: 1fr;
  }
}
.metric-card {
  background: var(--primary-soft);
  border-radius: var(--radius-sm);
  padding: 14px;
  text-align: center;
}
.metric-label {
  font-size: 12px;
  color: var(--text-sub);
}
.metric-val {
  font-size: 24px;
  font-weight: 700;
  color: var(--primary);
  margin: 6px 0 2px;
}
.diff-summary {
  display: flex;
  gap: 10px;
}
.diff-section {
  margin-top: 8px;
}
.diff-item {
  padding: 6px 10px;
  border-radius: 6px;
  margin-bottom: 4px;
  font-size: 13px;
  font-family: ui-monospace, Consolas, monospace;
}
.diff-item.added { background: var(--ok-bg); color: var(--ok); }
.diff-item.disappeared { background: var(--danger-bg); color: var(--danger); }
.diff-item.persisted { background: var(--border-soft); color: var(--text-sub); }
.finding {
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 14px;
  margin-bottom: 12px;
  background: var(--card);
}
.finding.assumption {
  border-color: var(--warn);
  background: var(--assumption-bg);
}
.finding-head {
  display: flex;
  gap: 6px;
  align-items: center;
  margin-bottom: 8px;
  flex-wrap: wrap;
}
.finding-title {
  font-size: 14px;
  font-weight: 600;
  color: var(--text);
}
.finding-desc {
  font-size: 13px;
  color: var(--text-sub);
  margin-top: 4px;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.finding-field {
  font-size: 12.5px;
  color: var(--text);
  margin-top: 4px;
}
/* 任务4：假设条目提示文本 */
.assumption-tip {
  margin-top: 10px;
  padding: 8px 12px;
  background: var(--warn-bg);
  border-left: 3px solid var(--warn);
  border-radius: 4px;
  font-size: 12.5px;
  color: var(--warn);
}
/* 任务4：证据块（默认折叠 + 工具栏） */
.evidence-block {
  margin-top: 10px;
}
.ev-toolbar {
  display: flex;
  gap: 8px;
  align-items: center;
}
.ev-body {
  margin-top: 8px;
  padding: 10px;
  background: var(--border-soft);
  border-radius: var(--radius-sm);
}
.ev-row {
  display: flex;
  gap: 10px;
  margin-bottom: 6px;
  align-items: baseline;
}
.ev-row code,
.ev-hash {
  font-family: ui-monospace, Consolas, monospace;
  font-size: 11.5px;
  color: var(--text-sub);
  word-break: break-all;
}
.ev-snippet {
  margin-top: 8px;
  background: var(--console-bg);
  color: var(--console-muted);
  padding: 8px;
  border-radius: 6px;
  font-size: 11.5px;
  font-family: ui-monospace, Consolas, monospace;
  overflow-x: auto;
}
.ev-list-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 0;
  border-bottom: 1px solid var(--border-soft);
}
.ev-list-item code {
  font-family: ui-monospace, Consolas, monospace;
  font-size: 12px;
}
.req-item {
  display: flex;
  gap: 10px;
  align-items: center;
  padding: 10px 0;
  border-bottom: 1px solid var(--border-soft);
  font-size: 13px;
}
.req-title {
  font-weight: 600;
  color: var(--text);
}
.pending-item {
  display: flex;
  gap: 10px;
  align-items: center;
  padding: 8px 0;
  border-bottom: 1px solid var(--border-soft);
  font-size: 13px;
}
.logs {
  background: var(--console-bg);
  color: var(--console-muted);
  padding: 14px;
  border-radius: var(--radius-sm);
  font-size: 12px;
  font-family: ui-monospace, Consolas, monospace;
  overflow-x: auto;
  line-height: 1.7;
}
/* P1-03：搜索结果命中报告段落时的临时高亮（含 reduced-motion 降级） */
.flash-highlight {
  outline: 2px solid var(--primary);
  outline-offset: 2px;
  animation: report-flash 1.8s ease-out;
}
@keyframes report-flash {
  0% { background: var(--primary-light); }
  100% { background: transparent; }
}
@media (prefers-reduced-motion: reduce) {
  .flash-highlight { animation: none; }
}
</style>