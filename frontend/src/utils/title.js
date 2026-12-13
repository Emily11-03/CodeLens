// 页面标题工具：统一格式「CodeLens｜页面名称｜项目名称」（项目名称可缺省）
export function setPageTitle(page, project) {
  const parts = ['CodeLens', page, project].filter(Boolean)
  document.title = parts.join('｜')
}