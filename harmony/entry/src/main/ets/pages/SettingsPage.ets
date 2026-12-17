/**
 * CodeLens 鸿蒙轻量端 - API 地址设置页（M-06）
 *
 * 约束：
 * - 仅配置并持久化后端 API 基地址（写入 preferences），不涉及任何业务写操作。
 * - 保存后全部页面经 ApiConfig.url() 统一使用该地址，杜绝硬编码回环地址。
 */
import { router } from '@kit.ArkUI'
import { ApiConfig } from '../common/ApiConfig'
import { LogUtil } from '../common/LogUtil'

@Entry
@Component
struct SettingsPage {
  @State apiBase: string = ''
  @State saved: boolean = false

  aboutToAppear(): void {
    this.init()
  }

  async init(): Promise<void> {
    try {
      await ApiConfig.loadSaved()
    } catch (e) {
      LogUtil.warn('SettingsPage', `loadSaved 失败: ${e}`)
    }
    this.apiBase = ApiConfig.getBase()
  }

  async save(): Promise<void> {
    const v = this.apiBase.trim()
    if (v.length === 0) {
      return
    }
    await ApiConfig.save(v)
    this.saved = true
    setTimeout(() => { this.saved = false }, 1500)
  }

  build() {
    Column({ space: 12 }) {
      Row({ space: 8 }) {
        Button('← 返回')
          .fontSize(12)
          .backgroundColor($r('app.color.primary_light'))
          .fontColor($r('app.color.primary'))
          .onClick(() => { router.back() })
        Text('API 地址设置')
          .fontSize(20)
          .fontColor($r('app.color.primary'))
      }
      .width('100%')
      .padding({ left: 16, right: 16, top: 16 })

      Text('填写真机 / 模拟器可访问的后端 API 基地址，需与 PC 处于同一局域网，例如 http://192.168.1.100:8000/api 。')
        .fontSize(12)
        .fontColor($r('app.color.text_sub'))
        .padding({ left: 16, right: 16 })

      TextInput({ text: this.apiBase, placeholder: 'http://192.168.1.100:8000/api' })
        .onChange((v: string) => { this.apiBase = v })
        .margin({ left: 16, right: 16 })
        .fontSize(13)

      Button(this.saved ? '已保存 ✓' : '保存并应用')
        .backgroundColor($r('app.color.primary'))
        .fontColor(Color.White)
        .margin({ left: 16, right: 16 })
        .onClick(() => { this.save() })

      Text('提示：保存后各页面通过 ApiConfig.url() 统一使用该地址，无需再修改源码。')
        .fontSize(11)
        .fontColor($r('app.color.text_sub'))
        .padding({ left: 16, right: 16 })
    }
    .width('100%')
    .height('100%')
    .alignItems(HorizontalAlign.Start)
  }
}