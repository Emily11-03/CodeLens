import { createRouter, createWebHistory } from 'vue-router'
import { setPageTitle } from '../utils/title'
import ProjectList from '../views/ProjectList.vue'
import ProjectDetailView from '../views/ProjectDetailView.vue'
import NewTaskView from '../views/NewTaskView.vue'
import TaskRunView from '../views/TaskRunView.vue'
import ReportView from '../views/ReportView.vue'
import KnowledgeBaseView from '../views/KnowledgeBaseView.vue'
import HelpView from '../views/HelpView.vue'
import RecyclBinView from '../views/RecyclBinView.vue'
import SearchView from '../views/SearchView.vue'
import MindNoteView from '../views/MindNoteView.vue'
import ExpOutlineView from '../views/ExpOutlineView.vue'
import MeetingParseView from '../views/MeetingParseView.vue'
import RiskPredictView from '../views/RiskPredictView.vue'
import PromptOptimizeView from '../views/PromptOptimizeView.vue'
import SrsGenerateView from '../views/SrsGenerateView.vue'
import DesignGenerateView from '../views/DesignGenerateView.vue'
import CoursewareAssistView from '../views/CoursewareAssistView.vue'
import ReportReviewView from '../views/ReportReviewView.vue'
import ReportCompareView from '../views/ReportCompareView.vue'
import SettingsView from '../views/SettingsView.vue'
import NotFoundView from '../views/NotFoundView.vue'

// 路由：首页 / 项目 / 任务 / 报告 / 知识库 / P1 业务页 / 提示词·SRS·设计·课件·报告检阅 / 设置 / 报告对比 / 只读分享 / 404
const routes = [
  { path: '/', name: 'home', component: ProjectList },
  { path: '/projects/:projectId', name: 'project-detail', component: ProjectDetailView },
  { path: '/projects/:projectId/new-task', name: 'new-task', component: NewTaskView },
  { path: '/tasks/:taskId/run', name: 'task-run', component: TaskRunView },
  { path: '/tasks/:taskId/report', name: 'report', component: ReportView },
  { path: '/tasks/:taskId/compare', name: 'task-compare', component: ReportCompareView },
  // 只读报告分享（无操作按钮）
  { path: '/share/report/:taskId', name: 'share-report', component: ReportView, meta: { readonly: true } },
  // M-01：知识库合并为单一入口，旧 /knowledge 重定向到 /knowledge-base
  { path: '/knowledge', redirect: '/knowledge-base' },
  // P1 真实业务页面（已全部落地）
  { path: '/knowledge-base', name: 'knowledge-base', component: KnowledgeBaseView },
  { path: '/mind-note', name: 'mind-note', component: MindNoteView },
  { path: '/exp-outline', name: 'exp-outline', component: ExpOutlineView },
  { path: '/meeting-parse', name: 'meeting-parse', component: MeetingParseView },
  { path: '/risk-predict', name: 'risk-predict', component: RiskPredictView },
  // 通用提示词优化 + 在职开发者专属 SRS / 设计生成
  { path: '/prompt-optimize', name: 'prompt-optimize', component: PromptOptimizeView },
  { path: '/srs-generate', name: 'srs-generate', component: SrsGenerateView },
  { path: '/design-generate', name: 'design-generate', component: DesignGenerateView },
  // 学生专属：课件辅助 / 报告检阅
  { path: '/courseware-assist', name: 'courseware-assist', component: CoursewareAssistView },
  { path: '/report-review', name: 'report-review', component: ReportReviewView },
  { path: '/settings', name: 'settings', component: SettingsView },
  { path: '/help', name: 'help', component: HelpView },
  { path: '/recycle-bin', name: 'recycle-bin', component: RecyclBinView },
  { path: '/search', name: 'search', component: SearchView },
  // 404 兜底
  { path: '/:pathMatch(.*)*', name: 'not-found', component: NotFoundView },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior() {
    return { top: 0 }
  },
})

// 分享由服务端校验（ReportView 经 /api/share/{token} 加载），路由不做本地令牌拦截，保证跨浏览器可用。
// P2-14：移除历史遗留的空守卫 `router.beforeEach(() => true)`（始终放行、无实际作用）。

// 动态页面标题：CodeLens｜页面名称（项目详情等页面会再补项目名称）
const PAGE_NAMES = {
  home: '项目列表',
  'project-detail': '项目详情',
  'new-task': '新建任务',
  'task-run': '任务运行',
  report: '审查报告',
  'task-compare': '报告对比',
  'share-report': '分享报告',
  knowledge: '知识库',
  'knowledge-base': '私有知识库管理',
  'mind-note': '代码思维流程笔记',
  'exp-outline': '实验文档知识提纲',
  'meeting-parse': '会议纪要解析',
  'risk-predict': '项目风险预测',
  'prompt-optimize': '大模型提示词优化',
  'srs-generate': '业务需求提取分析（SRS 生成）',
  'design-generate': '概要&详细设计生成',
  'courseware-assist': '课件辅助模块',
  'report-review': '报告检阅模块',
  settings: '个人设置',
  help: '帮助中心',
  'recycle-bin': '回收站',
  search: '全局搜索',
  'not-found': '页面不存在',
}
router.afterEach((to) => {
  setPageTitle(PAGE_NAMES[to.name] || '')
})

export default router