import { AbilityConstant, UIAbility, Want } from '@kit.AbilityKit'
import { hilog } from '@kit.PerformanceAnalysisKit'
import { window } from '@kit.ArkUI'
import { ApiConfig } from '../common/ApiConfig'

const TAG: string = 'CodeLensEntryAbility'
const DOMAIN: number = 0x0000

/**
 * 应用入口 Ability：加载任务列表页作为首页。
 * 页面清单见 resources/base/profile/main_pages.json。
 */
export default class EntryAbility extends UIAbility {
  onCreate(want: Want, launchParam: AbilityConstant.LaunchParam): void {
    hilog.info(DOMAIN, TAG, 'EntryAbility onCreate')
  }

  onDestroy(): void {
    hilog.info(DOMAIN, TAG, 'EntryAbility onDestroy')
  }

  async onWindowStageCreate(windowStage: window.WindowStage): Promise<void> {
    // M-06：启动时 await 加载已保存的 API 地址，确保首屏请求使用正确地址（原 loadSaved 未 await）
    try { await ApiConfig.loadSaved() } catch (e) { /* preferences 不可用，降级默认地址 */ }
    windowStage.loadContent('pages/TaskListPage', (err) => {
      if (err.code) {
        hilog.error(DOMAIN, TAG, 'Failed to load content: %{public}s', JSON.stringify(err))
        return
      }
      hilog.info(DOMAIN, TAG, 'Succeeded in loading the content of TaskListPage')
    })
  }

  onWindowStageDestroy(): void {
    hilog.info(DOMAIN, TAG, 'EntryAbility onWindowStageDestroy')
  }

  onForeground(): void {
    hilog.info(DOMAIN, TAG, 'EntryAbility onForeground')
  }

  onBackground(): void {
    hilog.info(DOMAIN, TAG, 'EntryAbility onBackground')
  }
}