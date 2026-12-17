/**
 * CodeLens 鸿蒙轻量端 - 实验文档知识提纲详情（只读查阅）
 *
 * 约束：仅查看后端已生成的提纲结果，不支持生成/上传。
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

interface KnowledgePoint {
  point?: string
  evidence_id?: string
  pending?: boolean
}

interface ExpOutline {
  outline_content?: string
  knowledge_points?: KnowledgePoint[]
  evidence_refs?: EvidenceRef[]
}

@Entry
@Component
struct ExpOutlineDetailPage {
  @State outline: ExpOutline | null = null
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
        ApiConfig.url(`/knowledge/exp-outline/${this.taskId}`), http.HttpRequestMethod.GET)
      if (resp.responseCode === 404) {
        this.errorMsg = '提纲结果尚未生成'
        return
      }
      if (resp.responseCode !== 200) {
        this.errorMsg = `加载失败（HTTP ${resp.responseCode}）`
        return
      }
      this.outline = JSON.parse(resp.result as string) as ExpOutline
    } catch (e) {
      this.errorMsg = `加载失败: ${e}`
      LogUtil.error('ExpOutlineDetailPage', this.errorMsg)
    } finally {
      this.loading = false
    }
  }

  build() {
    Column() {
      Text('实验文档知识提纲')
        .fontSize(20).fontColor($r('app.color.primary')).margin({ top: 16, bottom: 12 })

      if (this.loading) {
        Text('加载中…').fontColor($r('app.color.text_sub'))
      } else if (this.errorMsg.length > 0) {
        Text(this.errorMsg).fontColor($r('app.color.danger'))
      } else if (this.outline != null) {
        Scroll() {
          Column() {
            Column() {
              Text('知识提纲').fontSize(15).fontColor($r('app.color.primary')).margin({ bottom: 6 })
              Text(this.outline!.outline_content ?? '').fontSize(13).fontColor($r('app.color.text_main'))
            }.width('100%').padding(12).margin({ bottom: 8 }).borderRadius(8).backgroundColor(Color.White)

            Column() {
              Text('知识点清单').fontSize(15).fontColor($r('app.color.primary')).margin({ bottom: 6 })
              ForEach(this.outline!.knowledge_points ?? [], (k: KnowledgePoint) => {
                Row() {
                  Text(`· ${k.point ?? ''}`).fontSize(13).fontColor($r('app.color.text_main')).layoutWeight(1)
                  if (k.evidence_id) {
                    Text(k.pending ? '⚠️ 待确认' : '✅ 已核验')
                      .fontSize(11).fontColor(k.pending ? $r('app.color.warn') : $r('app.color.ok'))
                  }
                }.width('100%').margin({ bottom: 6 })
              }, (k: KnowledgePoint, i: number) => `${i}`)
            }.width('100%').padding(12).margin({ bottom: 8 }).borderRadius(8).backgroundColor(Color.White)
          }.width('100%').padding({ left: 16, right: 16 })
        }.layoutWeight(1)
      }
    }
    .width('100%').height('100%').backgroundColor($r('app.color.bg'))
  }
}