/**
 * CodeLens 鸿蒙轻量端 - 会议纪要解析结果（只读查阅）
 *
 * 约束：仅查看后端已解析结果（需求/待办/风险），不支持上传/解析发起。
 */
import { http } from '@kit.NetworkKit'
import { router } from '@kit.ArkUI'
import { LogUtil } from '../common/LogUtil'
import { ApiConfig } from '../common/ApiConfig'

interface EvidenceRef {
  evidence_id?: string
  file_path?: string
  line_start?: number
  line_end?: number
  pending?: boolean
}

interface RequireItem {
  item?: string
  status?: string
  evidence_id?: string
  pending?: boolean
}

interface TodoItem {
  item?: string
  owner?: string
}

interface RiskItem {
  item?: string
  level?: string
  evidence_id?: string
  pending?: boolean
}

interface MeetingResult {
  requirements?: RequireItem[]
  todos?: TodoItem[]
  risks?: RiskItem[]
  evidence_refs?: EvidenceRef[]
}

@Entry
@Component
struct MeetingResultPage {
  @State result: MeetingResult | null = null
  @State loading: boolean = true
  @State errorMsg: string = ''
  @State taskId: string = ''

  aboutToAppear(): void {
    ApiConfig.loadSaved()
    const p = router.getParams() as unknown as Record<string, string>
    this.taskId = p?.taskId ?? ''
    this.load()
  }

  async load(): Promise<void> {
    this.loading = true
    this.errorMsg = ''
    try {
      const resp = await http.createHttp().request(
        ApiConfig.url(`/knowledge/meeting/${this.taskId}`), http.HttpRequestMethod.GET)
      if (resp.responseCode === 404) {
        this.errorMsg = '会议纪要解析结果尚未生成'
        return
      }
      if (resp.responseCode !== 200) {
        this.errorMsg = `加载失败（HTTP ${resp.responseCode}）`
        return
      }
      this.result = JSON.parse(resp.result as string) as MeetingResult
    } catch (e) {
      this.errorMsg = `加载失败: ${e}`
      LogUtil.error('MeetingResultPage', this.errorMsg)
    } finally {
      this.loading = false
    }
  }

  build() {
    Column() {
      Text('会议纪要解析结果')
        .fontSize(20).fontColor($r('app.color.primary')).margin({ top: 16, bottom: 12 })

      if (this.loading) {
        Text('加载中…').fontColor($r('app.color.text_sub'))
      } else if (this.errorMsg.length > 0) {
        Text(this.errorMsg).fontColor($r('app.color.danger'))
      } else if (this.result != null) {
        Scroll() {
          Column() {
            this.ListSection('业务需求', (this.result!.requirements ?? []).map(
              (r: RequireItem) => `${r.item ?? ''}${r.status ? '（' + r.status + '）' : ''}`))
            this.ListSection('待办清单', (this.result!.todos ?? []).map(
              (t: TodoItem) => `${t.item ?? ''}${t.owner ? ' — ' + t.owner : ''}`))
            this.ListSection('风险提示', (this.result!.risks ?? []).map(
              (k: RiskItem) => `[${k.level ?? 'medium'}] ${k.item ?? ''}`))
          }.width('100%').padding({ left: 16, right: 16 })
        }.layoutWeight(1)
      }
    }
    .width('100%').height('100%').backgroundColor($r('app.color.bg'))
  }

  @Builder
  ListSection(title: string, lines: string[]) {
    Column() {
      Text(title).fontSize(15).fontColor($r('app.color.primary')).margin({ bottom: 6 })
      if (lines.length === 0) {
        Text('无').fontSize(12).fontColor($r('app.color.text_sub'))
      } else {
        ForEach(lines, (line: string, i: number) => {
          Text(`· ${line}`).fontSize(13).fontColor($r('app.color.text_main')).margin({ bottom: 4 })
        })
      }
    }.alignItems(HorizontalAlign.Start).width('100%').padding(12).margin({ bottom: 8 })
    .borderRadius(8).backgroundColor(Color.White)
  }
}