/**
 * CodeLens 鸿蒙轻量端 - 私有知识库文档列表（只读查阅）
 *
 * 约束：仅查看已生成/导入的知识库文档，不支持上传/删除/发起任务。
 * 复用后端 REST API，ArkUI 声明式，API 26，vp 布局，青绿鎏金国风主题。
 */
import { http } from '@kit.NetworkKit'
import { LogUtil } from '../common/LogUtil'
import { ApiConfig } from '../common/ApiConfig'

interface KnowledgeDoc {
  id: string
  title: string
  doc_type?: string
  source_type?: string
  content?: string
  created_at?: string
}

@Entry
@Component
struct KnowledgeListPage {
  @State docs: KnowledgeDoc[] = []
  @State loading: boolean = true
  @State errorMsg: string = ''

  aboutToAppear(): void {
    ApiConfig.loadSaved()
    this.loadDocs()
  }

  async loadDocs(): Promise<void> {
    this.loading = true
    this.errorMsg = ''
    try {
      const resp = await http.createHttp().request(
        ApiConfig.url('/knowledge/documents'), http.HttpRequestMethod.GET)
      if (resp.responseCode !== 200) {
        this.errorMsg = `加载失败（HTTP ${resp.responseCode}）`
        return
      }
      const body = JSON.parse(resp.result as string) as Record<string, KnowledgeDoc[]>
      this.docs = body.items ?? []
    } catch (e) {
      this.errorMsg = `加载失败: ${e}`
      LogUtil.error('KnowledgeListPage', this.errorMsg)
    } finally {
      this.loading = false
    }
  }

  build() {
    Column() {
      Text('私有知识库（只读查阅）')
        .fontSize(20).fontColor($r('app.color.primary')).margin({ top: 16, bottom: 16 })

      if (this.loading) {
        Text('加载中…').fontColor($r('app.color.text_sub'))
      } else if (this.errorMsg.length > 0) {
        Text(this.errorMsg).fontColor($r('app.color.danger'))
      } else if (this.docs.length === 0) {
        Text('暂无文档').fontColor($r('app.color.text_sub'))
      } else {
        List({ space: 8 }) {
          ForEach(this.docs, (d: KnowledgeDoc) => {
            ListItem() {
              this.DocCard(d)
            }
          }, (d: KnowledgeDoc) => d.id)
        }
        .layoutWeight(1).width('100%').padding({ left: 16, right: 16 })
      }

      Button('刷新')
        .backgroundColor($r('app.color.primary')).fontColor(Color.White)
        .margin({ bottom: 16 }).onClick(() => this.loadDocs())
    }
    .width('100%').height('100%').backgroundColor($r('app.color.bg'))
  }

  @Builder
  DocCard(d: KnowledgeDoc) {
    Column() {
      Row() {
        Text(d.title).fontSize(15).fontColor($r('app.color.text_main')).fontWeight(FontWeight.Medium)
        Blank()
        Text(d.doc_type ?? 'manual').fontSize(11).fontColor($r('app.color.primary'))
          .padding({ left: 8, right: 8, top: 2, bottom: 2 })
          .backgroundColor($r('app.color.primary_light')).borderRadius(10)
      }.width('100%')
      Text(d.content ?? '').fontSize(12).fontColor($r('app.color.text_sub')).maxLines(2).margin({ top: 8 })
      Text(d.created_at ?? '').fontSize(10).fontColor($r('app.color.text_sub')).margin({ top: 6 })
    }
    .width('100%').padding(12).borderRadius(8).backgroundColor(Color.White)
  }
}