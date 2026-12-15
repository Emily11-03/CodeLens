<!-- 帮助中心（v3.0 4.2 / F-01）：静态路由，无后端依赖。
  分节：快速开始 / 核心概念 / 功能地图 / 常见问题 / 快捷键 / 反馈。
  支持 /help#章节 锚点；顶栏 ? 或 Ctrl+/ 可直达。
-->
<template>
  <div class="help-page">
    <div class="card help-hero">
      <h1 class="help-h1">CodeLens 帮助中心</h1>
      <p class="help-lead">多智能体代码审查工作台 · 每条结论都绑定证据并经独立脚本核验。下面 1 分钟带你上手。</p>
      <div class="hero-actions">
        <button class="btn btn-primary" @click="replayTour">▶ 重播新手引导</button>
        <button class="btn btn-secondary" @click="goStart">快速开始</button>
      </div>
    </div>

    <div class="help-toc card">
      <span class="toc-label">目录</span>
      <a v-for="s in sections" :key="s.id" :href="`#${s.id}`" class="toc-link">{{ s.label }}</a>
    </div>

    <!-- 快速开始 -->
    <section id="quickstart" class="card">
      <div class="card-title"><span class="title-bar"></span>快速开始（3 步）</div>
      <ol class="steps">
        <li><b>创建项目</b>：在「项目列表」新建项目，上传源码（支持 zip 或多文件）。</li>
        <li><b>发起审查任务</b>：进入项目详情，点击「发起审查任务」，用一句话写下审查目标（如"审查硬编码密钥"）。</li>
        <li><b>查看证据化报告</b>：运行页实时展示进度；完成后查看九段式报告，每条结论均附证据与核验状态。</li>
      </ol>
    </section>

    <!-- 核心概念 -->
    <section id="concepts" class="card">
      <div class="card-title"><span class="title-bar"></span>核心概念</div>
      <div class="concept-grid">
        <div class="concept"><div class="c-title">证据绑定</div><div class="c-desc">每条结论必须绑定文件路径 + 行号 + 文本片段指纹（evidence_id）。</div></div>
        <div class="concept"><div class="c-title">独立核验</div><div class="c-desc">由纯标准库脚本校验证据真实性（路径存在 / 行号有效 / 指纹匹配）。</div></div>
        <div class="concept"><div class="c-title">假设降级</div><div class="c-desc">核验失败的结论不能作为正式结论，自动降级为「假设」并标注待人工确认。</div></div>
        <div class="concept"><div class="c-title">来源标识</div><div class="c-desc">页面顶部徽标如实标注数据来源：本地规则引擎 / 后端专项任务流水线（真实 / 降级模拟）。</div></div>
      </div>
    </section>

    <!-- 功能地图 -->
    <section id="map" class="card">
      <div class="card-title"><span class="title-bar"></span>功能地图</div>
      <div class="map-table-wrap">
        <table class="map-table">
          <thead><tr><th>功能</th><th>说明</th><th>数据来源</th><th>入口</th></tr></thead>
          <tbody>
            <tr v-for="m in features" :key="m.name">
              <td class="mt-name">{{ m.name }}</td>
              <td>{{ m.desc }}</td>
              <td><span class="tag" :class="m.srcClass">{{ m.src }}</span></td>
              <td class="mt-to"><router-link :to="m.to">{{ m.to }}</router-link></td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <!-- 常见问题 -->
    <section id="faq" class="card">
      <div class="card-title"><span class="title-bar"></span>常见问题</div>
      <details v-for="(q, i) in faqs" :key="i" class="faq-item">
        <summary>{{ q.q }}</summary>
        <p>{{ q.a }}</p>
      </details>
    </section>

    <!-- 快捷键 -->
    <section id="shortcuts" class="card">
      <div class="card-title"><span class="title-bar"></span>快捷键</div>
      <div class="kbd-list">
        <div class="kbd-row"><kbd>Ctrl</kbd> + <kbd>K</kbd><span>打开全局搜索（项目 / 任务 / 知识库文档）</span></div>
        <div class="kbd-row"><kbd>?</kbd><span>打开帮助中心</span></div>
        <div class="kbd-row"><kbd>Ctrl</kbd> + <kbd>/</kbd><span>打开帮助中心</span></div>
        <div class="kbd-row"><kbd>Esc</kbd><span>关闭当前浮层 / 弹窗</span></div>
        <div class="kbd-row"><kbd>←</kbd> <kbd>→</kbd><span>新手引导上一步 / 下一步</span></div>
      </div>
    </section>

    <!-- 反馈 -->
    <section id="feedback" class="card">
      <div class="card-title"><span class="title-bar"></span>反馈</div>
      <p class="text-sub">遇到问题或有改进建议？可在项目仓库提交 Issue，或在答辩演示中直接反馈给开发者。</p>
    </section>
  </div>
</template>

<script setup>
import { onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { setBreadcrumb } from '../composables/useBreadcrumb'
import { setPageTitle } from '../utils/title'
import { resetOnboarding } from '../composables/useOnboarding'
import { CAPABILITY } from '../config/capabilities'

const router = useRouter()

const sections = [
  { id: 'quickstart', label: '快速开始' },
  { id: 'concepts', label: '核心概念' },
  { id: 'map', label: '功能地图' },
  { id: 'faq', label: '常见问题' },
  { id: 'shortcuts', label: '快捷键' },
  { id: 'feedback', label: '反馈' },
]

const features = [
  { name: '代码审查', desc: '上传项目，执行证据化代码审查与九段式报告', src: '后端 Agent', srcClass: 'tag-info', to: '/' },
  { name: '私有知识库', desc: '导入规范/需求文档，作为分析辅助证据源；支持批量打标签（持久化）与全局搜索定位', src: '后端', srcClass: 'tag-info', to: '/knowledge-base' },
  { name: '代码思维流程笔记', desc: '基于项目代码梳理执行流程与知识点', src: '后端专项任务', srcClass: 'tag-info', to: '/mind-note' },
  { name: '实验文档知识提纲', desc: '导入实验文档生成知识提纲与知识点', src: '本地规则 / 后端（视路径）', srcClass: 'tag-warn', to: '/exp-outline' },
  { name: '会议纪要解析', desc: '解析会议纪要，输出需求/待办/风险', src: '后端专项任务', srcClass: 'tag-info', to: '/meeting-parse' },
  { name: '项目风险预测', desc: '结合代码与知识库预判潜在风险', src: '后端专项任务', srcClass: 'tag-info', to: '/risk-predict' },
  { name: '提示词优化', desc: '优化提示词并给出模型/技能/插件建议', src: '本地规则引擎', srcClass: 'tag-warn', to: '/prompt-optimize' },
  { name: 'SRS 生成', desc: '从业务描述提取结构化需求文档', src: '本地规则引擎', srcClass: 'tag-warn', to: '/srs-generate' },
  { name: '概要&详细设计', desc: '基于 SRS 生成概要与详细设计', src: '本地规则引擎', srcClass: 'tag-warn', to: '/design-generate' },
  { name: '课件辅助', desc: '生成知识框架笔记（纯文字/文档结构版）', src: '本地规则引擎', srcClass: 'tag-warn', to: '/courseware-assist' },
  { name: '报告检阅', desc: '逐条输出风险清单（位置/问题/建议）', src: '本地规则引擎', srcClass: 'tag-warn', to: '/report-review' },
]

const faqs = [
  { q: '上传有什么限制？', a: CAPABILITY.upload.faq },
  { q: '取消任务后还会产出结论吗？', a: CAPABILITY.cancel.faq },
  { q: '「核验通过」和「假设」有什么区别？', a: '核验通过 = 证据脚本校验通过，可作为正式结论；假设 = 证据不足或核验失败，仅供参考，需人工确认。' },
  { q: '分享链接能对外公开吗？', a: CAPABILITY.share.faq },
  { q: '三种身份有什么区别？', a: CAPABILITY.identity.faq },
  { q: '实时事件是怎么来的？', a: '任务状态来自事件流（SSE）；降级模拟模式下执行很快，你看到的可能是执行快照。' },
]

function replayTour() { resetOnboarding(); router.push('/') }
function goStart() { document.getElementById('quickstart')?.scrollIntoView({ behavior: 'smooth' }) }

onMounted(() => {
  setPageTitle('帮助中心')
  setBreadcrumb([{ label: '首页', to: '/' }, { label: '帮助中心' }])
})
</script>

<style scoped>
.help-page { display: flex; flex-direction: column; gap: var(--section-gap); }
.help-hero { background: linear-gradient(135deg, var(--primary-soft), var(--card-bg)); }
.help-h1 { font-size: var(--fs-display); font-weight: 700; color: var(--text-primary); }
.help-lead { font-size: var(--fs-lead); color: var(--text-secondary); margin-top: 10px; line-height: 1.7; }
.hero-actions { display: flex; gap: 12px; margin-top: 18px; flex-wrap: wrap; }

.help-toc { display: flex; align-items: center; gap: 14px; flex-wrap: wrap; padding: 14px 20px; }
.toc-label { font-size: 12px; color: var(--text-secondary); font-weight: 600; }
.toc-link { font-size: 13px; color: var(--primary); text-decoration: none; padding: 3px 8px; border-radius: 6px; }
.toc-link:hover { background: var(--primary-soft); }

.steps { padding-left: 22px; display: flex; flex-direction: column; gap: 10px; font-size: 14px; color: var(--text-primary); line-height: 1.7; }
.steps b { color: var(--primary); }

.concept-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 12px; }
.concept { border: 1px solid var(--border); border-radius: var(--radius-sm); padding: 14px 16px; background: var(--card-bg); }
.c-title { font-size: 14px; font-weight: 600; color: var(--primary); }
.c-desc { font-size: 13px; color: var(--text-secondary); margin-top: 6px; line-height: 1.6; }

.map-table-wrap { overflow-x: auto; }
.map-table { border-collapse: collapse; width: 100%; min-width: 640px; }
.map-table th, .map-table td { border: 1px solid var(--border); padding: 9px 12px; text-align: left; vertical-align: top; font-size: 13px; white-space: normal; word-break: break-word; }
.map-table th { background: var(--primary-soft); color: var(--primary); font-weight: 600; }
.mt-name { font-weight: 600; color: var(--text-primary); white-space: nowrap; }
.mt-to { color: var(--text-secondary); white-space: nowrap; }

.faq-item { border-bottom: 1px solid var(--border-soft); padding: 10px 0; }
.faq-item summary { font-size: 14px; font-weight: 600; color: var(--text-primary); cursor: pointer; list-style: none; }
.faq-item summary::-webkit-details-marker { display: none; }
.faq-item summary::before { content: '▸ '; color: var(--primary); }
.faq-item[open] summary::before { content: '▾ '; }
.faq-item p { font-size: 13px; color: var(--text-secondary); margin-top: 8px; line-height: 1.7; padding-left: 18px; }

.kbd-list { display: flex; flex-direction: column; gap: 10px; }
.kbd-row { display: flex; align-items: center; gap: 8px; font-size: 13px; color: var(--text-secondary); }
kbd {
  display: inline-block; min-width: 22px; text-align: center;
  padding: 2px 8px; border: 1px solid var(--border); border-bottom-width: 2px;
  border-radius: 6px; background: var(--card-bg); color: var(--text-primary);
  font-family: ui-monospace, Consolas, monospace; font-size: 12px;
}
</style>