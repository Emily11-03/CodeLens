/**
 * CodeLens 鸿蒙轻量端 - 任务列表页（首页 + 导航枢纽）
 *
 * 约束：
 * - 仅查看，不实现文件上传/任务发起（严格匹配项目方案承诺）
 * - 复用后端同一套 REST API
 * - ArkUI 声明式范式，API 26，vp 布局单位，青绿鎏金国风主题
 * - 作为导航入口：可进入知识库列表，并据任务类型进入报告/笔记/提纲/纪要/风险详情页
 */
import { http } from '@kit.NetworkKit'
import { router } from '@kit.ArkUI'
import { LogUtil } from '../common/LogUtil'
import { ApiConfig } from '../common/ApiConfig'
import { loadIdentityLabel, loadIdentityKey, saveIdentity, IDENTITY_KEYS, IDENTITY_LABELS } from '../common/IdentityStore'

// 任务状态枚举（与后端一致）
type TaskStatus = 'queued' | 'running' | 'partial_success' | 'succeeded' | 'failed' | 'cancelled'

// 任务数据结构
interface TaskItem {
  id: string
  project_id: string
  goal: string
  status: TaskStatus
  task_type?: string
  error_message: string | null
  created_at: string | null
}

@Entry
@Component
struct TaskListPage {
  @State tasks: TaskItem[] = []
  @State loading: boolean = true
  @State errorMsg: string = ''
  // 身份标签与可选身份（仅展示与本地切换）
  @State identityLabel: string = ''
  @State identityKey: string = ''
  @State identityKeys: string[] = IDENTITY_KEYS

  aboutToAppear(): void {
    ApiConfig.loadSaved()
    this.loadIdentity()
    this.loadTasks()
  }

  // 读取本地存储身份（仅展示）
  async loadIdentity(): Promise<void> {
    try {
      this.identityKey = await loadIdentityKey()
      this.identityLabel = await loadIdentityLabel()
    } catch (e) {
      this.identityLabel = ''
      this.identityKey = ''
    }
  }

  // 切换身份并持久化
  async switchIdentity(key: string): Promise<void> {
    await saveIdentity(key)
    this.identityKey = key
    this.identityLabel = IDENTITY_LABELS[key] || key
  }

  // 拉取任务列表
  async loadTasks(): Promise<void> {
    this.loading = true
    this.errorMsg = ''
    try {
      const resp = await http.createHttp().request(ApiConfig.url('/tasks'), http.HttpRequestMethod.GET)
      // P2-11：先按响应码分支，非 200 展示后端 detail
      if (resp.responseCode !== 200) {
        this.errorMsg = `加载失败（HTTP ${resp.responseCode}）`
        return
      }
      const body = JSON.parse(resp.result as string) as TaskItem[]
      this.tasks = body
    } catch (e) {
      this.errorMsg = `加载失败: ${e}`
      LogUtil.error('TaskListPage', this.errorMsg)
    } finally {
      this.loading = false
    }
  }

  // 状态文案：区分“未发现问题”与“任务运行失败”，含 cancelled
  statusText(s: TaskStatus): string {
    if (s === 'succeeded') return '成功'
    if (s === 'failed') return '运行失败'
    if (s === 'partial_success') return '部分成功'
    if (s === 'running') return '运行中'
    if (s === 'queued') return '排队中'
    if (s === 'cancelled') return '已取消'
    return s
  }

  // 状态色（复用 color.json，禁止硬编码色值）
  statusColor(s: TaskStatus): ResourceColor {
    if (s === 'succeeded') return $r('app.color.ok')
    if (s === 'failed') return $r('app.color.danger')
    if (s === 'partial_success') return $r('app.color.warn')
    if (s === 'cancelled') return $r('app.color.text_sub')
    return $r('app.color.text_sub')
  }

  // 任务类型 → 详情页（专项任务），无对应返回空
  detailPage(t: TaskItem): string {
    if (t.task_type === 'code_mind_note') return 'pages/MindNoteDetailPage'
    if (t.task_type === 'exp_outline') return 'pages/ExpOutlineDetailPage'
    if (t.task_type === 'meeting_parse') return 'pages/MeetingResultPage'
    if (t.task_type === 'risk_predict') return 'pages/RiskResultPage'
    return ''
  }

  detailLabel(t: TaskItem): string {
    if (t.task_type === 'code_mind_note') return '查看笔记'
    if (t.task_type === 'exp_outline') return '查看提纲'
    if (t.task_type === 'meeting_parse') return '查看纪要'
    if (t.task_type === 'risk_predict') return '查看风险'
    return ''
  }

  build() {
    Column() {
      // 顶部标题栏
      Text('CodeLens 任务列表')
        .fontSize(20)
        .fontColor($r('app.color.primary'))
        .margin({ top: 16, bottom: 8 })

      // 身份选择行（本地切换并持久化）
      Row() {
        Text('身份：')
          .fontSize(12)
          .fontColor($r('app.color.text_sub'))
        ForEach(this.identityKeys, (k: string) => {
          Text(IDENTITY_LABELS[k] || k)
            .fontSize(11)
            .fontColor(this.identityKey === k ? Color.White : $r('app.color.primary'))
            .padding({ left: 8, right: 8, top: 4, bottom: 4 })
            .margin({ right: 6 })
            .backgroundColor(this.identityKey === k ? $r('app.color.primary') : $r('app.color.primary_light'))
            .borderRadius(10)
            .onClick(() => this.switchIdentity(k))
        }, (k: string) => k)
      }
      .width('100%')
      .padding({ left: 16, right: 16 })
      .margin({ bottom: 8 })

      // 顶部导航：知识库入口 + API 设置入口（M-06 真机可配地址）
      Row({ space: 8 }) {
        Button('私有知识库')
          .backgroundColor($r('app.color.gold'))
          .fontColor(Color.White)
          .fontSize(12)
          .onClick(() => { router.pushUrl({ url: 'pages/KnowledgeListPage' }) })
        Button('API 设置')
          .backgroundColor($r('app.color.primary'))
          .fontColor(Color.White)
          .fontSize(12)
          .onClick(() => { router.pushUrl({ url: 'pages/SettingsPage' }) })
      }
      .width('100%')
      .padding({ left: 16, right: 16 })
      .margin({ bottom: 8 })

      if (this.loading) {
        Text('加载中…').fontColor($r('app.color.text_sub'))
      } else if (this.errorMsg.length > 0) {
        Text(this.errorMsg).fontColor($r('app.color.danger'))
      } else if (this.tasks.length === 0) {
        Text('暂无任务').fontColor($r('app.color.text_sub'))
      } else {
        // 任务列表
        List({ space: 8 }) {
          ForEach(this.tasks, (t: TaskItem) => {
            ListItem() {
              this.TaskCard(t)
            }
          }, (t: TaskItem) => t.id)
        }
        .layoutWeight(1)
        .width('100%')
        .padding({ left: 16, right: 16 })
      }

      // 底部刷新按钮
      Button('刷新')
        .backgroundColor($r('app.color.primary'))
        .fontColor(Color.White)
        .margin({ bottom: 16 })
        .onClick(() => this.loadTasks())
    }
    .width('100%')
    .height('100%')
    .backgroundColor($r('app.color.bg'))
  }

  // 任务卡片（@Builder 声明式复用）
  @Builder
  TaskCard(t: TaskItem) {
    Column() {
      Row() {
        Text(this.statusText(t.status))
          .fontSize(12)
          .fontColor(this.statusColor(t.status))
          .padding({ left: 8, right: 8, top: 2, bottom: 2 })
          .backgroundColor($r('app.color.primary_light'))
          .borderRadius(10)
        Blank()
        Text(t.created_at ?? '').fontSize(10).fontColor($r('app.color.text_sub'))
      }.width('100%')

      Text(t.goal)
        .fontSize(14)
        .fontColor($r('app.color.text_main'))
        .maxLines(2)
        .margin({ top: 8 })

      if (t.error_message != null) {
        Text(`错误：${t.error_message}`)
          .fontSize(11)
          .fontColor($r('app.color.danger'))
          .margin({ top: 4 })
      }

      // 操作按钮：报告 + （专项任务）对应详情页
      Row() {
        Button('查看报告')
          .backgroundColor($r('app.color.gold'))
          .fontColor(Color.White)
          .fontSize(12)
          .onClick(() => {
            router.pushUrl({ url: 'pages/ReportDetailPage', params: { taskId: t.id } })
          })
        if (this.detailPage(t).length > 0) {
          Button(this.detailLabel(t))
            .backgroundColor($r('app.color.primary'))
            .fontColor(Color.White)
            .fontSize(12)
            .margin({ left: 8 })
            .onClick(() => {
              router.pushUrl({ url: this.detailPage(t), params: { taskId: t.id } })
            })
        }
      }
      .margin({ top: 8 })
    }
    .width('100%')
    .padding(12)
    .borderRadius(8)
    .backgroundColor(Color.White)
  }
}