/**
 * 日志工具（鸿蒙端通用）。
 * 中文注释区分功能模块，代码命名用英文。
 */
export class LogUtil {
  static info(tag: string, msg: string): void {
    console.info(`[${tag}] ${msg}`)
  }
  static error(tag: string, msg: string): void {
    console.error(`[${tag}] ${msg}`)
  }
}