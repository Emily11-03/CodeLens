import { preferences } from '@kit.ArkData'
import { common } from '@kit.AbilityKit'

/**
 * 鸿蒙端 API 地址集中配置（P0-4）。
 *
 * - 默认地址由构建期注入（此处给出局域网样例，不再是设备回环 127.0.0.1）。
 * - 运行时可覆盖：通过设置页写入 preferences 并持久化。
 * - 所有页面统一使用 ApiConfig.url(path) 拼接，禁止再硬编码 localhost/127.0.0.1。
 */
export class ApiConfig {
  // 构建期默认地址（真机/模拟器需与后端正向同局域网；请按实际部署修改）。
  // P1-5：运行时可经「API 设置」页覆盖并持久化（SettingsPage → ApiConfig.save），EntryAbility 启动时 await loadSaved。
  // 如需构建期注入，可在此常量或 build-profile 中按部署环境替换；默认值为样例，请按真实部署调整。
  private static readonly DEFAULT_BASE: string = 'http://192.168.1.100:8000/api'
  private static override: string = ''
  private static readonly PREF_NAME: string = 'codelens'
  private static readonly PREF_KEY: string = 'api_base'

  // 当前生效的 API 基地址
  static getBase(): string {
    return ApiConfig.override.length > 0 ? ApiConfig.override : ApiConfig.DEFAULT_BASE
  }

  // 拼接完整请求地址
  static url(path: string): string {
    return `${ApiConfig.getBase()}${path}`
  }

  // 启动时加载运行时覆盖地址（失败降级为默认地址）
  static async loadSaved(): Promise<void> {
    try {
      const ctx = getContext() as common.UIAbilityContext
      const pref = await preferences.getPreferences(ctx, ApiConfig.PREF_NAME)
      const val = await pref.get(ApiConfig.PREF_KEY, '') as string
      if (val && val.length > 0) {
        ApiConfig.override = val
      }
    } catch (e) {
      // preferences 不可用：保持默认地址
    }
  }

  // 保存运行时覆盖地址并持久化
  static async save(base: string): Promise<void> {
    ApiConfig.override = base
    try {
      const ctx = getContext() as common.UIAbilityContext
      const pref = await preferences.getPreferences(ctx, ApiConfig.PREF_NAME)
      await pref.put(ApiConfig.PREF_KEY, base)
      await pref.flush()
    } catch (e) {
      // 持久化失败：仅本次会话内存生效
    }
  }
}