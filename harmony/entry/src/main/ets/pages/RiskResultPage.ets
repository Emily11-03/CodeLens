/**
 * CodeLens 鸿蒙轻量端 - 项目风险预测详情（只读查阅）
 *
 * 约束：仅查看后端已预测结果，不支持发起预测。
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

interface RiskItem {
  title?: string
  level?: string
  description?: string
  evidence_id?: string
  pending?: boolean
}

interface RiskResult {
  risk_level?: string
  risks?: RiskItem[]
  evidence_refs?: EvidenceRef[]
}

@Entry
@Component
struct RiskResultPage {
  @State result: RiskResult | null = null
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
        ApiConfig.url(`/knowledge/risk/${this.taskId}`), http.HttpRequestMethod.GET)
      if (resp.responseCode === 404) {
        this.errorMsg = '风险预测结果尚未生成'
        return
      }
      if (resp.responseCode !== 200) {
        this.errorMsg = `加载失败（HTTP ${resp.responseCode}）`
        return
      }
      this.result = JSON.parse(resp.result as string) as RiskResult
    } catch (e) {
      this.errorMsg = `加载失败: ${e}`
      LogUtil.error('RiskResultPage', this.errorMsg)
    } finally {
      this.loading = false
    }
  }

  riskColor(level?: string): ResourceColor {
    if (level === 'high') return $r('app.color.danger')
    if (level === 'medium') return $r('app.color.warn')
    return $r('app.color.ok')
  }

  build() {
    Column() {
      Text('项目风险预测')
        .fontSize(20).fontColor($r('app.color.primary')).margin({ top: 16, bottom: 12 })

      if (this.loading) {
        Text('加载中…').fontColor($r('app.color.text_sub'))
      } else if (this.errorMsg.length > 0) {
        Text(this.errorMsg).fontColor($r('app.color.danger'))
      } else if (this.result != null) {
        Scroll() {
          Column() {
            Row() {
              Text('综合风险等级').fontSize(13).fontColor($r('app.color.text_sub'))
              Text(this.result!.risk_level ?? 'medium')
                .fontSize(13).fontColor(this.riskColor(this.result!.risk_level))
                .padding({ left: 8, right: 8, top: 2, bottom: 2 })
                .backgroundColor($r('app.color.primary_light')).borderRadius(10).margin({ left: 8 })
            }.width('100%').padding(12).margin({ bottom: 8 }).borderRadius(8).backgroundColor(Color.White)

            ForEach(this.result!.risks ?? [], (r: RiskItem) => {
              Column() {
                Row() {
                  Text(r.level ?? 'medium')
                    .fontSize(11).fontColor(this.riskColor(r.level))
                    .padding({ left: 6, right: 6, top: 2, bottom: 2 })
                    .backgroundColor($r('app.color.primary_light')).borderRadius(8)
                  Text(r.title ?? '').fontSize(14).fontColor($r('app.color.text_main'))
                    .fontWeight(FontWeight.Medium).margin({ left: 8 }).layoutWeight(1)
                }.width('100%')
                if (r.description) {
                  Text(r.description).fontSize(12).fontColor($r('app.color.text_sub')).margin({ top: 8 })
                }
                if (r.evidence_id) {
                  Text(r.pending ? '⚠️ 证据待确认' : '✅ 证据核验通过')
                    .fontSize(11).fontColor(r.pending ? $r('app.color.warn') : $r('app.color.ok')).margin({ top: 6 })
                }
              }.alignItems(HorizontalAlign.Start).width('100%').padding(12).margin({ bottom: 8 })
              .borderRadius(8).backgroundColor(Color.White)
            }, (r: RiskItem, i: number) => `${i}`)
          }.width('100%').padding({ left: 16, right: 16 })
        }.layoutWeight(1)
      }
    }
    .width('100%').height('100%').backgroundColor($r('app.color.bg'))
  }
}