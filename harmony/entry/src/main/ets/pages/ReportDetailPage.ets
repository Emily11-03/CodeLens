/**
 * CodeLens 鸿蒙轻量端 - 报告详情查看页（九段式，只读）
 *
 * 约束：仅展示后端已生成的九段式报告（含需求映射段），不做上传/发起。
 * 复用后端同一套 REST API，ArkUI 声明式，API 26。
 */
import { http } from '@kit.NetworkKit'
import { router } from '@kit.ArkUI'
import { LogUtil } from '../common/LogUtil'
import { ApiConfig } from '../common/ApiConfig'

interface EvidenceDetail {
  id?: string
  file_path?: string
  line_start?: number
  line_end?: number
  check_passed?: boolean
  check_reason?: string
}

interface FindingItem {
  id?: string
  title?: string
  description?: string
  severity?: string
  category?: string
  impact?: string
  suggestion?: string
  is_assumption?: boolean
  evidence?: EvidenceDetail
}

interface ReqMapping {
  requirement?: string
  status?: string
  evidence_file?: string
  evidence_line?: string
  note?: string
}

interface PendingItem {
  finding_id?: string
  title?: string
  reason?: string
}

// 报告数据结构（与后端九段式对应）
interface ReportData {
  id: string
  task_id: string
  summary: string
  scope: string
  overall_conclusion: string
  findings: FindingItem[]
  evidences: EvidenceDetail[]
  requirement_mapping: ReqMapping[]
  pending_items: PendingItem[]
  execution_log: string
  disclaimer: string
  meta: object
  created_at: string | null
}

@Entry
@Component
struct ReportDetailPage {
  @State report: ReportData | null = null
  @State loading: boolean = true
  @State errorMsg: string = ''
  @State taskId: string = ''

  aboutToAppear(): void {
    ApiConfig.loadSaved()
    const params = router.getParams() as unknown as Record<string, string>
    this.taskId = params?.taskId ?? ''
    this.loadReport()
  }

  // 拉取报告
  async loadReport(): Promise<void> {
    this.loading = true
    this.errorMsg = ''
    try {
      const resp = await http.createHttp().request(
        ApiConfig.url(`/tasks/${this.taskId}/report`),
        http.HttpRequestMethod.GET)
      // P2-11：按响应码分支，非 200 展示具体提示（如报告尚未生成）
      if (resp.responseCode === 404) {
        this.errorMsg = '报告尚未生成'
        return
      }
      if (resp.responseCode !== 200) {
        this.errorMsg = `加载失败（HTTP ${resp.responseCode}）`
        return
      }
      this.report = JSON.parse(resp.result as string) as ReportData
    } catch (e) {
      this.errorMsg = `加载失败: ${e}`
      LogUtil.error('ReportDetailPage', this.errorMsg)
    } finally {
      this.loading = false
    }
  }

  reqStatusText(s?: string): string {
    if (s === 'found') return '找到证据'
    if (s === 'conflict') return '发现冲突'
    if (s === 'not_found') return '未找到证据'
    if (s === 'unknown') return '无法判断'
    return s ?? ''
  }

  reqStatusColor(s?: string): ResourceColor {
    if (s === 'found') return $r('app.color.ok')
    if (s === 'conflict') return $r('app.color.danger')
    if (s === 'not_found') return $r('app.color.warn')
    return $r('app.color.text_sub')
  }

  build() {
    Column() {
      Text('审查报告')
        .fontSize(20)
        .fontColor($r('app.color.primary'))
        .margin({ top: 16, bottom: 16 })

      if (this.loading) {
        Text('加载中…').fontColor($r('app.color.text_sub'))
      } else if (this.errorMsg.length > 0) {
        Text(this.errorMsg).fontColor($r('app.color.danger'))
      } else if (this.report != null) {
        Scroll() {
          Column() {
            // 1. 任务摘要
            this.Section('1. 任务摘要', this.report!.summary)
            // 2. 分析范围
            this.Section('2. 分析范围', this.report!.scope)
            // 3. 总体结论
            this.Section('3. 总体结论', this.report!.overall_conclusion)

            // 4. 问题清单（逐条展开）
            Column() {
              Text('4. 问题清单').fontSize(15).fontColor($r('app.color.primary')).margin({ bottom: 6 })
              if ((this.report!.findings ?? []).length === 0) {
                Text('未发现问题').fontSize(13).fontColor($r('app.color.text_sub'))
              } else {
                ForEach(this.report!.findings ?? [], (f: FindingItem) => {
                  this.FindingBlock(f)
                }, (f: FindingItem, i: number) => `${i}`)
              }
            }
            .alignItems(HorizontalAlign.Start).width('100%').padding(12).margin({ bottom: 8 })
            .borderRadius(8).backgroundColor(Color.White)

            // 5. 证据详情（逐条展开）
            Column() {
              Text('5. 证据详情').fontSize(15).fontColor($r('app.color.primary')).margin({ bottom: 6 })
              if ((this.report!.evidences ?? []).length === 0) {
                Text('无证据').fontSize(13).fontColor($r('app.color.text_sub'))
              } else {
                ForEach(this.report!.evidences ?? [], (e: EvidenceDetail) => {
                  Row() {
                    Text(`${e.file_path ?? ''}:${e.line_start ?? 0}-${e.line_end ?? 0}`)
                      .fontSize(12).fontColor($r('app.color.text_main')).layoutWeight(1)
                    Text(e.check_passed ? 'PASSED' : 'FAILED')
                      .fontSize(11).fontColor(e.check_passed ? $r('app.color.ok') : $r('app.color.warn'))
                  }.width('100%').margin({ bottom: 6 })
                }, (e: EvidenceDetail, i: number) => `${i}`)
              }
            }
            .alignItems(HorizontalAlign.Start).width('100%').padding(12).margin({ bottom: 8 })
            .borderRadius(8).backgroundColor(Color.White)

            // 6. 需求映射（四态）
            Column() {
              Text('6. 需求映射').fontSize(15).fontColor($r('app.color.primary')).margin({ bottom: 6 })
              if ((this.report!.requirement_mapping ?? []).length === 0) {
                Text('无需求映射').fontSize(13).fontColor($r('app.color.text_sub'))
              } else {
                ForEach(this.report!.requirement_mapping ?? [], (rm: ReqMapping) => {
                  Row() {
                    Text(this.reqStatusText(rm.status))
                      .fontSize(11).fontColor(this.reqStatusColor(rm.status))
                      .padding({ left: 6, right: 6, top: 2, bottom: 2 })
                      .backgroundColor($r('app.color.primary_light')).borderRadius(8)
                    Text(rm.requirement ?? '').fontSize(13).fontColor($r('app.color.text_main')).margin({ left: 8 })
                    if (rm.note) {
                      Text(`— ${rm.note}`).fontSize(11).fontColor($r('app.color.text_sub')).margin({ left: 6 })
                    }
                  }.width('100%').margin({ bottom: 6 })
                }, (rm: ReqMapping, i: number) => `${i}`)
              }
            }
            .alignItems(HorizontalAlign.Start).width('100%').padding(12).margin({ bottom: 8 })
            .borderRadius(8).backgroundColor(Color.White)

            // 7. 待确认事项
            Column() {
              Text('7. 待确认事项').fontSize(15).fontColor($r('app.color.primary')).margin({ bottom: 6 })
              if ((this.report!.pending_items ?? []).length === 0) {
                Text('无').fontSize(13).fontColor($r('app.color.text_sub'))
              } else {
                ForEach(this.report!.pending_items ?? [], (p: PendingItem) => {
                  Text(`· ${p.title ?? ''} — ${p.reason ?? ''}`)
                    .fontSize(12).fontColor($r('app.color.warn')).margin({ bottom: 4 })
                }, (p: PendingItem, i: number) => `${i}`)
              }
            }
            .alignItems(HorizontalAlign.Start).width('100%').padding(12).margin({ bottom: 8 })
            .borderRadius(8).backgroundColor(Color.White)

            // 8. 执行记录
            this.Section('8. 执行记录', this.report!.execution_log ?? '无')
            // 9. 免责声明
            this.Section('9. 免责声明', this.report!.disclaimer ?? '')
          }.width('100%').padding({ left: 16, right: 16 })
        }
        .layoutWeight(1)
      }
    }
    .width('100%')
    .height('100%')
    .backgroundColor($r('app.color.bg'))
  }

  // 单条 Finding 展开块
  @Builder
  FindingBlock(f: FindingItem) {
    Column() {
      Row() {
        Text(f.severity ?? 'medium')
          .fontSize(11).fontColor($r('app.color.warn'))
          .padding({ left: 6, right: 6, top: 2, bottom: 2 })
          .backgroundColor($r('app.color.primary_light')).borderRadius(8)
        Text(f.is_assumption ? '⚠️ 待确认·假设' : '✅ 核验通过')
          .fontSize(11).fontColor(f.is_assumption ? $r('app.color.warn') : $r('app.color.ok')).margin({ left: 6 })
      }.width('100%')
      Text(f.title ?? '').fontSize(14).fontColor($r('app.color.text_main')).fontWeight(FontWeight.Medium).margin({ top: 6 })
      if (f.description) {
        Text(f.description).fontSize(12).fontColor($r('app.color.text_sub')).margin({ top: 4 })
      }
      if (f.suggestion) {
        Text(`建议：${f.suggestion}`).fontSize(12).fontColor($r('app.color.text_main')).margin({ top: 4 })
      }
      if (f.evidence) {
        Text(`证据 ${f.evidence.file_path ?? ''}:${f.evidence.line_start ?? 0}-${f.evidence.line_end ?? 0}`)
          .fontSize(11).fontColor($r('app.color.text_sub')).margin({ top: 6 })
        Text(`evidence_id：${f.evidence.id ?? ''}`)
          .fontSize(11).fontColor($r('app.color.text_sub')).margin({ top: 2 })
        if (f.evidence.check_reason) {
          Text(`核验原因：${f.evidence.check_reason}`)
            .fontSize(11).fontColor($r('app.color.text_sub')).margin({ top: 2 })
        }
      }
    }
    .alignItems(HorizontalAlign.Start).width('100%').padding(10).margin({ bottom: 8 })
    .borderRadius(6).backgroundColor($r('app.color.primary_light'))
  }

  // 报告段落（@Builder 复用）
  @Builder
  Section(title: string, content: string) {
    Column() {
      Text(title)
        .fontSize(15)
        .fontColor($r('app.color.primary'))
        .margin({ bottom: 6 })
      Text(content)
        .fontSize(13)
        .fontColor($r('app.color.text_main'))
    }
    .width('100%')
    .padding(12)
    .margin({ bottom: 8 })
    .borderRadius(8)
    .backgroundColor(Color.White)
  }
}