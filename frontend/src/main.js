import { createApp } from 'vue'
import App from './App.vue'
import router from './router'
import './styles/global.css'
import { pushToast } from './composables/useToast'
import { setFatalError } from './composables/useFatalError'
import tooltip from './utils/tooltip'
import { applyStoredPreferences } from './composables/usePreferences'

const app = createApp(App)

// 全局统一异常处理：区分「渲染错误」与「普通异常」。
// 渲染错误（info 以 render 开头）会导致页面残缺，展示明确的错误页而非仅 Toast；其余异常仍走 Toast。
app.config.errorHandler = (err, instance, info) => {
  console.error(err, info)
  const isRenderError = typeof info === 'string' && info.indexOf('render') === 0
  if (isRenderError) {
    setFatalError(err?.message || String(err))
  } else {
    pushToast('error', '页面发生异常：' + (err?.message || String(err)))
  }
}

// 全局 v-tooltip 指令：统一文本截断悬浮提示样式
app.directive('tooltip', tooltip)

// 应用本地个性化偏好（护眼模式 / 卡片密度）
applyStoredPreferences()

app.use(router).mount('#app')