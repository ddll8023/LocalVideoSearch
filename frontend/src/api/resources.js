/** 资源站 API 请求封装：站点增删改、启停、连接测试及目录同步 */
import request from '@/utils/request'

export function getResourceSites() {
  return request.post('/api/v1/resources/sites/list', {})
}

export function getResourceSiteDetail(siteId) {
  return request.post('/api/v1/resources/sites/detail', { site_id: siteId })
}

export function toggleResourceSite(siteId) {
  return request.post('/api/v1/resources/sites/toggle', { site_id: siteId })
}

export function testResourceSite(siteId) {
  return request.post('/api/v1/resources/sites/test', { site_id: siteId })
}

/**
 * 创建资源站
 * @param {Object} siteData - 站点数据（snake_case：site_id/name/base_url/enabled/timeout/search_endpoint/page_param/action_param）
 * @returns {Promise} 新建站点
 */
export function createResourceSite(siteData) {
  return request.post('/api/v1/resources/sites', siteData)
}

/**
 * 更新资源站
 * @param {string} siteId - 站点 ID
 * @param {Object} siteData - 待更新字段的可选子集（snake_case，site_id 不可改）
 * @returns {Promise} 更新后站点
 */
export function updateResourceSite(siteId, siteData) {
  return request.post('/api/v1/resources/sites/update', {
    site_id: siteId,
    ...siteData
  })
}

/**
 * 删除资源站
 * @param {string} siteId - 站点 ID
 * @returns {Promise} 删除结果
 */
export function deleteResourceSite(siteId) {
  return request.post('/api/v1/resources/sites/delete', { site_id: siteId })
}

/**
 * 批量测试全部已启用资源站
 * @returns {Promise} 批量测试结果（total/success_count/failed_count/results）
 */
export function testAllResourceSites() {
  // 批量测试逐站请求耗时较长，避免被全局默认 30 秒超时中断
  return request.post('/api/v1/resources/sites/test-all', {}, { timeout: 300000 })
}

/**
 * 导出资源站配置
 * @returns {Promise} 配置数据（sites 数组）
 */
export function exportResourceConfig() {
  return request.post('/api/v1/resources/config/export', {})
}

/**
 * 导入资源站配置
 * @param {Array} sites - 站点配置数组（snake_case 字段）
 * @returns {Promise} 导入结果（imported_count/message）
 */
export function importResourceConfig(sites) {
  return request.post('/api/v1/resources/config/import', { sites })
}

/**
 * 查询资源站目录同步状态
 * @returns {Promise} 最近同步时间与新增/启用/禁用数量
 */
export function getResourceCatalogStatus() {
  return request.post('/api/v1/resources/catalog/status', {})
}

/**
 * 立即同步资源站目录
 * @returns {Promise} 同步结果（synced_at/catalog_total/added/enabled/disabled/url_updated）
 */
export function syncResourceCatalog() {
  // 同步需要逐站探测，耗时可能超过默认 30 秒
  return request.post('/api/v1/resources/catalog/sync', {}, { timeout: 300000 })
}

/**
 * 调整站点顺序
 * @param {Array<string>} siteIds - 目标顺序的站点 ID
 * @returns {Promise} 保存后的站点顺序
 */
export function reorderResourceSites(siteIds) {
  return request.post('/api/v1/resources/sites/reorder', { site_ids: siteIds })
}

/**
 * 切换全局站点排序模式
 * @param {string} mode - manual 或 auto
 * @returns {Promise} 当前排序模式
 */
export function setResourceSortMode(mode) {
  return request.post('/api/v1/resources/sites/sort-mode', { mode })
}
