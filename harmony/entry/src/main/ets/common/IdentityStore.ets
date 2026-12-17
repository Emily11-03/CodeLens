/**
 * CodeLens 鸿蒙轻量端 - 身份本地存储读取/写入工具
 *
 * 约束：
 * - 身份仅存储在本机 preferences，用于展示身份标签与个性化
 * - 不新增上传、任务发起业务
 * - 读取失败时降级返回空字符串，不阻断页面
 */
import { preferences } from '@kit.ArkData'
import { common } from '@kit.AbilityKit'

// 身份 key → 标签映射（与前端 IDENTITIES 保持一致）
export const IDENTITY_LABELS: Record<string, string> = {
  'student': '计算机专业学生',
  'engineer': '在职程序员',
  'freelance': '自由开发者',
}

// 可选身份键（用于身份选择）
export const IDENTITY_KEYS: string[] = ['student', 'engineer', 'freelance']

const PREF_NAME = 'codelens'
const PREF_KEY = 'identity'

// 读取本地身份标签（异步，失败返回空字符串）
export async function loadIdentityLabel(): Promise<string> {
  try {
    const ctx = getContext() as common.UIAbilityContext
    const pref = await preferences.getPreferences(ctx, PREF_NAME)
    const val = await pref.get(PREF_KEY, '') as string
    if (val && val.length > 0) {
      return IDENTITY_LABELS[val] || val
    }
    return ''
  } catch (e) {
    // preferences 不可用时静默降级
    return ''
  }
}

// 读取本地身份 key（异步，失败返回空字符串）
export async function loadIdentityKey(): Promise<string> {
  try {
    const ctx = getContext() as common.UIAbilityContext
    const pref = await preferences.getPreferences(ctx, PREF_NAME)
    return await pref.get(PREF_KEY, '') as string
  } catch (e) {
    return ''
  }
}

// 写入身份 key（供鸿蒙端身份选择页使用），持久化到 preferences
export async function saveIdentity(key: string): Promise<void> {
  try {
    const ctx = getContext() as common.UIAbilityContext
    const pref = await preferences.getPreferences(ctx, PREF_NAME)
    await pref.put(PREF_KEY, key)
    await pref.flush()
  } catch (e) {
    // 持久化失败静默忽略
  }
}