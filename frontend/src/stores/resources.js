/** 资源站 Store：维护站点列表、统计、测试结果及目录同步状态 */
import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

import {
  createResourceSite,
  deleteResourceSite,
  getResourceCatalogStatus,
  getResourceSites,
  reorderResourceSites,
  setResourceSortMode,
  syncResourceCatalog,
  testAllResourceSites,
  testResourceSite,
  toggleResourceSite,
  updateResourceSite
} from '@/api/resources'

export const useResourceStore = defineStore('resources', () => {
  const sites = ref([])
  const remoteStats = ref(null)
  const loading = ref(false)
  const error = ref('')
  const testingMap = ref({})
  const togglingMap = ref({})
  const testResultMap = ref({})
  const catalogStatus = ref(null)
  const catalogSyncing = ref(false)
  const sortMode = ref('manual')

  const enabledSites = computed(() => sites.value.filter((site) => site.enabled))
  const stats = computed(() => ({
    total: remoteStats.value?.total_sites ?? sites.value.length,
    enabled: remoteStats.value?.enabled_sites ?? enabledSites.value.length,
    disabled:
      remoteStats.value?.disabled_sites ?? sites.value.length - enabledSites.value.length
  }))

  const fetchSites = async () => {
    loading.value = true
    error.value = ''
    try {
      const response = await getResourceSites()
      sites.value = response.data?.lists || []
      remoteStats.value = response.data?.stats || null
      sortMode.value = response.data?.sort_mode || 'manual'
      return response.data
    } catch (fetchError) {
      error.value = fetchError.message
      throw fetchError
    } finally {
      loading.value = false
    }
  }

  const toggleSite = async (siteId) => {
    togglingMap.value = { ...togglingMap.value, [siteId]: true }
    error.value = ''
    try {
      const response = await toggleResourceSite(siteId)
      const nextEnabled = response.data?.enabled
      if (sortMode.value === 'auto') {
        await fetchSites()
      } else {
        sites.value = sites.value.map((site) =>
          site.site_id === siteId
            ? { ...site, enabled: typeof nextEnabled === 'boolean' ? nextEnabled : !site.enabled }
            : site
        )
        if (remoteStats.value) {
          const enabledCount = sites.value.filter((site) => site.enabled).length
          remoteStats.value = {
            ...remoteStats.value,
            total_sites: sites.value.length,
            enabled_sites: enabledCount,
            disabled_sites: sites.value.length - enabledCount
          }
        }
      }
      return response.data
    } catch (toggleError) {
      error.value = toggleError.message
      throw toggleError
    } finally {
      togglingMap.value = { ...togglingMap.value, [siteId]: false }
    }
  }

  const testSite = async (siteId) => {
    testingMap.value = { ...testingMap.value, [siteId]: true }
    try {
      const response = await testResourceSite(siteId)
      testResultMap.value = {
        ...testResultMap.value,
        [siteId]: response.data
      }
      return response.data
    } catch (testError) {
      testResultMap.value = {
        ...testResultMap.value,
        [siteId]: {
          site_id: siteId,
          success: false,
          message: '连接失败',
          error: testError.message,
          elapsed_ms: 0
        }
      }
      throw testError
    } finally {
      testingMap.value = { ...testingMap.value, [siteId]: false }
    }
  }

  const testEnabledSites = async () => {
    const enabledIds = enabledSites.value.map((site) => site.site_id)
    const testingPatch = Object.fromEntries(enabledIds.map((siteId) => [siteId, true]))
    testingMap.value = { ...testingMap.value, ...testingPatch }
    try {
      const response = await testAllResourceSites()
      const results = response.data?.results || []
      const resultPatch = Object.fromEntries(
        results.map((result) => [result.site_id, result])
      )
      testResultMap.value = { ...testResultMap.value, ...resultPatch }
      return response.data
    } finally {
      const donePatch = Object.fromEntries(enabledIds.map((siteId) => [siteId, false]))
      testingMap.value = { ...testingMap.value, ...donePatch }
    }
  }

  const fetchCatalogStatus = async () => {
    const response = await getResourceCatalogStatus()
    catalogStatus.value = response.data || null
    return catalogStatus.value
  }

  const syncCatalog = async () => {
    if (catalogSyncing.value) return null
    catalogSyncing.value = true
    error.value = ''
    try {
      const response = await syncResourceCatalog()
      catalogStatus.value = response.data || null
      await fetchSites()
      return response.data
    } catch (syncError) {
      error.value = syncError.message
      throw syncError
    } finally {
      catalogSyncing.value = false
    }
  }

  /** 仅按给定 siteIds 原地调整前端站点顺序，供防抖或失败回滚使用 */
  const applyLocalOrder = (siteIds) => {
    const byId = new Map(sites.value.map((site) => [site.site_id, site]))
    const ordered = []
    const seen = new Set()
    for (const id of siteIds) {
      const site = byId.get(id)
      if (site && !seen.has(id)) {
        ordered.push(site)
        seen.add(id)
      }
    }
    for (const site of sites.value) {
      if (!seen.has(site.site_id)) {
        ordered.push(site)
      }
    }
    sites.value = ordered
  }

  /** 清空各站点的连接测试结果缓存 */
  const clearTestResults = () => {
    testResultMap.value = {}
  }

  /** 保存站点顺序；refresh=false 时保持当前本地列表顺序，避免防抖提交触发整表重刷 */
  const reorderSites = async (siteIds, { refresh = true } = {}) => {
    error.value = ''
    try {
      const response = await reorderResourceSites(siteIds)
      if (refresh) {
        await fetchSites()
      }
      return response.data
    } catch (reorderError) {
      error.value = reorderError.message
      throw reorderError
    }
  }

  const changeSortMode = async (mode) => {
    error.value = ''
    try {
      const response = await setResourceSortMode(mode)
      sortMode.value = response.data?.mode || mode
      await fetchSites()
      return response.data
    } catch (sortError) {
      error.value = sortError.message
      throw sortError
    }
  }

  const createSite = async (siteData) => {
    error.value = ''
    try {
      const response = await createResourceSite(siteData)
      await fetchSites()
      return response.data
    } catch (createError) {
      error.value = createError.message
      throw createError
    }
  }

  const updateSite = async (siteId, siteData) => {
    error.value = ''
    try {
      const response = await updateResourceSite(siteId, siteData)
      await fetchSites()
      return response.data
    } catch (updateError) {
      error.value = updateError.message
      throw updateError
    }
  }

  const deleteSite = async (siteId) => {
    error.value = ''
    try {
      const response = await deleteResourceSite(siteId)
      const restResults = { ...testResultMap.value }
      delete restResults[siteId]
      testResultMap.value = restResults
      await fetchSites()
      return response.data
    } catch (deleteError) {
      error.value = deleteError.message
      throw deleteError
    }
  }

  return {
    sites,
    remoteStats,
    loading,
    error,
    testingMap,
    togglingMap,
    testResultMap,
    catalogStatus,
    catalogSyncing,
    sortMode,
    enabledSites,
    stats,
    fetchSites,
    fetchCatalogStatus,
    syncCatalog,
    applyLocalOrder,
    clearTestResults,
    reorderSites,
    changeSortMode,
    toggleSite,
    testSite,
    testEnabledSites,
    createSite,
    updateSite,
    deleteSite
  }
})
