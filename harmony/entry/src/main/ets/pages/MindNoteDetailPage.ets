/**
 * CodeLens 鸿蒙轻量端 - 代码思维流程笔记详情（只读查阅）
 *
 * 约束：仅查看后端已生成的笔记结果，不支持生成/上传。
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

interface MindNote {
  content?: string
  outline?: string[]
  evidence_refs?: EvidenceRef[]
  knowledge_doc_refs?: string[]
}

@Entry
@Component
struct MindNoteDetailPage {
  @State note: MindNote | null = null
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
        ApiConfig.url(`/knowledge/mind-note/${this.taskId}`), http.HttpRequestMethod.GET)
      if (resp.responseCode === 404) {
        this.errorMsg = '笔记结果尚未生成'
        return
      }
      if (resp.responseCode !== 200) {
        this.errorMsg = `加载失败（HTTP ${resp.responseCode}）`
        return
      }
      this.note = JSON.parse(resp.result as string) as MindNote
    } catch (e) {
      this.errorMsg = `加载失败: ${e}`
      LogUtil.error('MindNoteDetailPage', this.errorMsg)
    } finally {
      this.loading = false
    }
  }

  build() {
    Column() {
      Text('代码思维流程笔记')
        .fontSize(20).fontColor($r('app.color.primary')).margin({ top: 16, bottom: 12 })

      if (this.loading) {
        Text('加载中…').fontColor($r('app.color.text_sub'))
      } else if (this.errorMsg.length > 0) {
        Text(this.errorMsg).fontColor($r('app.color.danger'))
      } else if (this.note != null) {
        Scroll() {
          Column() {
            this.Section('笔记内容', this.note!.content ?? '')
            Text('知识提纲').fontSize(15).fontColor($r('app.color.primary')).margin({ top: 8, bottom: 6 })
            ForEach(this.note!.outline ?? [], (o: string, i: number) => {
              Text(`${i + 1}. ${o}`).fontSize(13).fontColor($r('app.color.text_main')).margin({ bottom: 4 })
            })
            this.EvidenceSection(this.note!.evidence_refs ?? [])
          }.width('100%').padding({ left: 16, right: 16 })
        }.layoutWeight(1)
      }
    }
    .width('100%').height('100%').backgroundColor($r('app.color.bg'))
  }

  @Builder
  Section(title: string, content: string) {
    Column() {
      Text(title).fontSize(15).fontColor($r('app.color.primary')).margin({ bottom: 6 })
      Text(content).fontSize(13).fontColor($r('app.color.text_main'))
    }
    .width('100%').padding(12).margin({ bottom: 8 }).borderRadius(8).backgroundColor(Color.White)
  }

  @Builder
  EvidenceSection(refs: EvidenceRef[]) {
    Column() {
      Text('证据引用').fontSize(15).fontColor($r('app.color.primary')).margin({ bottom: 6 })
      ForEach(refs, (r: EvidenceRef) => {
        Column() {
          Text(`${r.file_path ?? ''}:${r.line_start ?? 0}-${r.line_end ?? 0}`)
            .fontSize(12).fontColor($r('app.color.text_main'))
          Text(`evidence_id: ${r.evidence_id ?? ''}`)
            .fontSize(11).fontColor($r('app.color.text_sub')).margin({ top: 2 })
          Text(r.pending ? '⚠️ 待人工确认' : '✅ 核验通过')
            .fontSize(11).fontColor(r.pending ? $r('app.color.warn') : $r('app.color.ok')).margin({ top: 2 })
        }
        .alignItems(HorizontalAlign.Start).width('100%').padding(8).margin({ bottom: 6 })
        .borderRadius(6).backgroundColor($r('app.color.primary_light'))
      }, (r: EvidenceRef, i: number) => `${i}`)
    }
    .width('100%').padding(12).margin({ bottom: 8 }).borderRadius(8).backgroundColor(Color.White)
  }
}