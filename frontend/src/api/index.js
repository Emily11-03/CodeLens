import axios from 'axios'
import { pushToast } from '../composables/useToast'

// API 客户端封装（前端不做业务校验，证据核验全部交给后端）
const api = axios.create({ baseURL: '/api' })

// 全局统一异常处理：网络异常 / 404 / 接口报错 / 5xx 分别提示（Toast）
// 单次请求若需自行处理错误可传 silence:true 跳过全局提示 ——
//   注意 axios 配置位置差异：GET 放第二个参数 config（axios.get(url, { silence:true })）；
//   POST 放第三个参数 config（axios.post(url, body, { silence:true })），否则不会被合并进 error.config。
api.interceptors.response.use(
  (resp) => {
    // 生成来源单一数据源（P1-03 / N-03）：后端对象若带 data_source，则注入统一的 _source 供徽标读取，
    // 页面禁止硬编码来源；降级模式标 degrade，真实平台标 backend-task。
    const d = resp.data
    if (d && typeof d === 'object' && !Array.isArray(d)
        && Object.prototype.hasOwnProperty.call(d, 'data_source')) {
      d._source = d.data_source === 'live' ? 'backend-task' : 'degrade'
    }
    return resp
  },
  (error) => {
    if (error.config && error.config.silence) return Promise.reject(error)
    const resp = error.response
    if (!resp) {
      pushToast('error', '网络异常：无法连接后端服务，请稍后重试')
    } else if (resp.status === 404) {
      pushToast('warning', resp.data?.detail || '请求的资源不存在（404）')
    } else if (resp.status >= 500) {
      pushToast('error', resp.data?.detail || '服务器异常，请稍后重试')
    } else {
      pushToast('error', resp.data?.detail || `请求失败（${resp.status}）`)
    }
    return Promise.reject(error)
  }
)

// 把对象转为 FormData（跳过空值），用于 FastAPI Form 接口
function toForm(obj) {
  const fd = new FormData()
  Object.entries(obj).forEach(([k, v]) => {
    if (v !== undefined && v !== null && v !== '') fd.append(k, v)
  })
  return fd
}

export default {
  // 项目
  listProjects: () => api.get('/projects').then(r => r.data),
  createProject: (form) => api.post('/projects', form).then(r => r.data),
  uploadFiles: (projectId, formData) =>
    api.post(`/projects/${projectId}/files`, formData).then(r => r.data),
  // P0-3：恢复 zip 上传封装（后端 POST /projects/{id}/uploadzip 自动解压）
  uploadZip: (projectId, file) => {
    const fd = new FormData()
    fd.append('file', file)
    return api.post(`/projects/${projectId}/uploadzip`, fd).then(r => r.data)
  },


  // 任务（代码审查）
  listTasks: (projectId, includeArchived = false) =>
    api.get('/tasks', {
      params: {
        ...(projectId ? { project_id: projectId } : {}),
        ...(includeArchived ? { include_archived: true } : {}),
      },
    }).then(r => r.data),
  // 后端 POST /tasks 使用 Form(...) 声明参数，必须提交 multipart/form-data。
  // 复用 toForm() 组装，避免 axios 默认 JSON 导致的 422 契约不匹配（P0-1）。
  createTask: (projectId, goal) =>
    api.post('/tasks', toForm({ project_id: projectId, goal })).then(r => r.data),
  getTask: (taskId) => api.get(`/tasks/${taskId}`).then(r => r.data),
  // 取消任务（queued / running）
  cancelTask: (taskId) => api.post(`/tasks/${taskId}/cancel`).then(r => r.data),
  // 归档 / 取消归档任务
  archiveTask: (taskId, archived = true) =>
    api.post(`/tasks/${taskId}/archive`, { archived }).then(r => r.data),
  // P2-9：彻底删除任务（回收站清空）
  deleteTask: (taskId) => api.delete(`/tasks/${taskId}`).then(r => r.data),
  // N-3：批量发起 / 批量彻底删除（返回成功与失败明细）
  batchCreateTasks: (projectIds, goal) =>
    api.post('/tasks/batch', toForm({ project_ids: projectIds.join(','), goal })).then(r => r.data),
  batchDeleteTasks: (ids) => api.post('/tasks/batch-delete', { ids }).then(r => r.data),

  // 报告 / 指标 / diff
  getReport: (taskId) => api.get(`/tasks/${taskId}/report`).then(r => r.data),
  exportReportUrl: (taskId) => `/api/tasks/${taskId}/report/export`,
  getMetrics: (taskId) => api.get(`/tasks/${taskId}/metrics`).then(r => r.data),
  getDiff: (taskId, compareTo) =>
    api.get(`/tasks/${taskId}/diff`, { params: compareTo ? { compare_to: compareTo } : {} }).then(r => r.data),

  // P1-6 通知中心（服务端）
  listNotifications: (params) => api.get('/notifications', { params }).then(r => r.data),
  readNotification: (id) => api.post('/notifications/read', { id }).then(r => r.data),
  readAllNotifications: () => api.post('/notifications/read-all').then(r => r.data),
  clearNotificationsApi: () => api.delete('/notifications').then(r => r.data),
  // P2-01：服务端删除单条通知（本地删除后刷新不再复活）
  deleteNotification: (id) => api.delete(`/notifications/${id}`).then(r => r.data),

  // P0-2 / N-4 报告分享（服务端令牌：签发 / 只读校验 / 撤销 / 访问统计）
  createShare: (taskId, expiresHours) =>
    api.post(`/tasks/${taskId}/share`, expiresHours ? { expires_hours: expiresHours } : {}).then(r => r.data),
  getShareInfo: (taskId) => api.get(`/tasks/${taskId}/share`).then(r => r.data),
  // N-01：多链接管理（列出全部链接 / 按链接撤销）
  listShares: (taskId) => api.get(`/tasks/${taskId}/shares`).then(r => r.data),
  revokeShareById: (taskId, shareId) => api.delete(`/tasks/${taskId}/shares/${shareId}`).then(r => r.data),
  getSharedReport: (token) => api.get(`/share/${token}`).then(r => r.data),
  revokeShare: (taskId) => api.delete(`/tasks/${taskId}/share`).then(r => r.data),

  // 知识库（私有知识库底层支撑）
  listKnowledge: (projectId) =>
    api.get('/knowledge/documents', { params: projectId ? { project_id: projectId } : {} }).then(r => r.data),
  createKnowledge: (form) => api.post('/knowledge/documents', form).then(r => r.data),

  deleteKnowledge: (docId) => api.delete(`/knowledge/documents/${docId}`).then(r => r.data),
  searchKnowledge: (q, projectId) =>
    api.get('/knowledge/search', { params: { q, ...(projectId ? { project_id: projectId } : {}) } }).then(r => r.data),
  // P2：全局聚合搜索（项目/任务/知识库内容）+ 知识文档标签持久化
  globalSearch: (q) => api.get('/search', { params: { q } }).then(r => r.data),
  updateKnowledgeTags: (docId, tags, tagColors) =>
    api.patch(`/knowledge/documents/${docId}`, { tags, tag_colors: tagColors }).then(r => r.data),
  // N-3：批量打标签 / 批量删除（一次请求，返回成功与失败明细）
  batchUpdateKnowledgeTags: (ids, tags, tagColors, mode = 'add') =>
    api.patch('/knowledge/documents/batch', { ids, tags, tag_colors: tagColors, mode }).then(r => r.data),
  batchDeleteKnowledge: (ids) =>
    api.post('/knowledge/documents/batch-delete', { ids }).then(r => r.data),

  // ===== P1 专项任务创建 =====
  createMindNote: (projectId, goal) =>
    api.post('/tasks/mind-note', toForm({ project_id: projectId, goal })).then(r => r.data),
  createRiskPredict: (projectId, goal) =>
    api.post('/tasks/risk-predict', toForm({ project_id: projectId, goal })).then(r => r.data),
  createExpOutline: (projectId, goal, file) => {
    const fd = toForm({ project_id: projectId, goal })
    if (file) fd.append('file', file)
    return api.post('/tasks/exp-outline', fd).then(r => r.data)
  },
  createMeetingParse: (projectId, goal, file) => {
    const fd = toForm({ project_id: projectId, goal })
    if (file) fd.append('file', file)
    return api.post('/tasks/meeting-parse', fd).then(r => r.data)
  },

  // ===== P1 专项任务结果查询（按 task_id）=====
  getMindNote: (taskId) => api.get(`/knowledge/mind-note/${taskId}`).then(r => r.data),
  getExpOutline: (taskId) => api.get(`/knowledge/exp-outline/${taskId}`).then(r => r.data),
  getMeeting: (taskId) => api.get(`/knowledge/meeting/${taskId}`).then(r => r.data),
  getRisk: (taskId) => api.get(`/knowledge/risk/${taskId}`).then(r => r.data),
}