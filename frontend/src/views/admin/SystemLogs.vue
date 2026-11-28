<!-- 系统日志页：分页筛选、详情查看、导出和清理系统/请求/操作日志 -->
<template>
  <section class="space-y-6">
    <header class="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
      <div>
        <h1 class="text-2xl font-semibold text-zinc-900">系统日志</h1>
        <p class="mt-1 text-sm text-zinc-500">系统、请求和操作日志。</p>
      </div>
      <div class="flex flex-wrap items-center gap-2">
        <button class="toolbar-button" type="button" :disabled="loading" @click="loadPageData">
          <font-awesome-icon :icon="['fas', 'rotate']" aria-hidden="true" />
          <span>刷新</span>
        </button>
        <AppSelect
          v-model="exportFormat"
          :options="exportFormatOptions"
          class="w-24"
          aria-label="导出格式"
        />
        <button class="toolbar-button" type="button" :disabled="exporting" @click="handleExportLogs">
          <font-awesome-icon :icon="['fas', exporting ? 'spinner' : 'file-export']" :class="{ 'fa-spin': exporting }" aria-hidden="true" />
          <span>导出</span>
        </button>
        <button class="toolbar-button text-red-600 hover:border-red-300 hover:text-red-700" type="button" :disabled="loading" @click="clearConfirmVisible = true">
          <font-awesome-icon :icon="['fas', 'ban']" aria-hidden="true" />
          <span>清理</span>
        </button>
      </div>
    </header>

    <div class="stagger-grid grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
      <div v-for="item in statItems" :key="item.label" class="surface rounded-lg p-5">
        <div class="flex items-center justify-between gap-3">
          <p class="text-sm text-zinc-500">{{ item.label }}</p>
          <font-awesome-icon :icon="item.icon" class="text-primary-700" aria-hidden="true" />
        </div>
        <p class="mt-3 text-2xl font-semibold text-zinc-900">{{ item.value }}</p>
      </div>
    </div>

    <div class="surface relative z-30 rounded-lg p-4">
      <div class="grid gap-3 lg:grid-cols-[150px_150px_180px_180px_1fr_auto]">
        <AppSelect
          v-model="filters.logType"
          :options="logTypeOptions"
          aria-label="日志类型"
        />
        <AppSelect
          v-model="filters.level"
          :options="levelOptions"
          aria-label="日志级别"
        />
        <input v-model="filters.startTime" class="field-input" type="datetime-local" />
        <input v-model="filters.endTime" class="field-input" type="datetime-local" />
        <input v-model="filters.keyword" class="field-input" type="search" placeholder="关键词 / IP / 动作" />
        <button class="primary-button" type="button" :disabled="loading" @click="handleSearch">
          <font-awesome-icon :icon="['fas', 'magnifying-glass']" aria-hidden="true" />
          <span>筛选</span>
        </button>
      </div>
    </div>

    <AppAlert v-if="error" :message="error" show-retry @retry="loadPageData" />

    <AppLoadingState v-if="loading && logs.length === 0" text="日志加载中" />
    <AppEmptyState v-else-if="logs.length === 0" title="暂无日志数据" description="当前筛选条件下没有匹配的日志。" />

    <div v-else class="surface surface-reveal overflow-hidden rounded-lg">
      <button
        v-for="item in logs"
        :key="item.id || `${item.timestamp}-${item.message}`"
        class="block w-full border-b border-zinc-100 px-4 py-3 text-left transition last:border-b-0 hover:bg-zinc-50"
        type="button"
        @click="selectedLog = item"
      >
        <div class="flex flex-wrap items-center gap-2 text-xs text-zinc-500">
          <span>{{ formatDateTime(item.timestamp || item.time) }}</span>
          <span :class="levelClassMap[item.level] || 'rounded bg-zinc-100 px-2 py-0.5 text-zinc-600'">
            {{ item.level || '-' }}
          </span>
          <span>{{ typeLabelMap[item.log_type] || item.log_type }}</span>
          <span
            v-if="item.operation_type"
            class="rounded bg-amber-50 px-2 py-0.5 text-amber-700"
          >
            {{ formatOperationType(item.operation_type) }}
          </span>
          <span v-if="item.client_ip" class="font-mono text-zinc-600">IP {{ item.client_ip }}</span>
          <span v-if="item.site">{{ item.site }}</span>
          <span v-if="item.elapsed_ms">{{ item.elapsed_ms }}ms</span>
        </div>
        <p class="mt-2 line-clamp-2 text-sm text-zinc-900">{{ item.message }}</p>
      </button>

      <div class="p-4">
        <AppPagination :pagination="pagination" :loading="loading" label="日志" @page-change="handlePageChange" />
      </div>
    </div>

    <AppModal v-model="detailVisible" title="日志详情" max-width="max-w-2xl">
      <p class="text-xs text-zinc-500">{{ formatDateTime(selectedLog?.timestamp || selectedLog?.time) }}</p>
      <dl class="mt-3 grid gap-3 text-sm sm:grid-cols-2">
        <div v-for="item in selectedLogFields" :key="item.label" class="rounded-md border border-zinc-100 bg-zinc-50 p-3">
          <dt class="text-xs text-zinc-500">{{ item.label }}</dt>
          <dd class="mt-1 break-words text-zinc-900">{{ item.value }}</dd>
        </div>
      </dl>
      <pre v-if="selectedLog?.exception" class="mt-4 max-h-64 overflow-auto rounded-md bg-zinc-950 p-4 text-xs leading-6 text-zinc-100">{{ selectedLog.exception }}</pre>

      <template #footer>
        <div class="flex justify-end gap-2">
          <button class="toolbar-button" type="button" @click="handleCopyLog">
            <font-awesome-icon :icon="['fas', 'copy']" aria-hidden="true" />
            <span>复制日志</span>
          </button>
          <button class="toolbar-button" type="button" @click="detailVisible = false">关闭</button>
        </div>
      </template>
    </AppModal>

    <AppConfirm
      v-model="clearConfirmVisible"
      title="清理日志"
      message="确认清理当前日志？将同时清理轮转备份，此操作不可恢复。"
      confirm-text="确认清理"
      danger
      :loading="clearLoading"
      @confirm="handleConfirmClear"
    />
  </section>
</template>

<script setup>
/**
 * 系统日志页
 * 功能描述：查询、过滤、分页、查看、导出和清理系统日志
 * 依赖组件：AppAlert、AppConfirm、AppEmptyState、AppLoadingState、AppModal、AppPagination
 */
import { computed, onMounted, reactive, ref } from 'vue'

import { useToastStore } from '@/stores/toast'
import { clearLogs, exportLogs, getLogStats, querySystemLogs } from '@/api/logs'
import { formatDateTime } from '@/utils/format'
import AppAlert from '@/components/base/AppAlert.vue'
import AppConfirm from '@/components/base/AppConfirm.vue'
import AppEmptyState from '@/components/base/AppEmptyState.vue'
import AppLoadingState from '@/components/base/AppLoadingState.vue'
import AppModal from '@/components/base/AppModal.vue'
import AppPagination from '@/components/base/AppPagination.vue'
import AppSelect from '@/components/base/AppSelect.vue'

const toast = useToastStore()

const filters = reactive({
  logType: '',
  level: '',
  startTime: '',
  endTime: '',
  keyword: ''
})
const logs = ref([])
const stats = ref({})
const pagination = ref({
  page: 1,
  page_size: 20,
  total: 0,
  total_pages: 0
})
const loading = ref(false)
const error = ref('')
const selectedLog = ref(null)
const exportFormat = ref('json')
const exporting = ref(false)
const clearConfirmVisible = ref(false)
const clearLoading = ref(false)

const typeLabelMap = {
  system: '系统',
  request: '请求',
  operation: '操作'
}

const exportFormatOptions = [
  { value: 'json', label: 'JSON' },
  { value: 'csv', label: 'CSV' }
]

const logTypeOptions = [
  { value: '', label: '全部类型' },
  { value: 'system', label: '系统' },
  { value: 'request', label: '请求' },
  { value: 'operation', label: '操作' }
]

const levelOptions = [
  { value: '', label: '全部级别' },
  { value: 'INFO', label: 'INFO' },
  { value: 'WARNING', label: 'WARNING' },
  { value: 'ERROR', label: 'ERROR' }
]

const levelClassMap = {
  INFO: 'rounded bg-primary-50 px-2 py-0.5 text-primary-700',
  WARNING: 'rounded bg-amber-50 px-2 py-0.5 text-amber-700',
  ERROR: 'rounded bg-red-50 px-2 py-0.5 text-red-700'
}

const operationLabelMap = {
  search: '搜索影片',
  view_detail: '查看详情',
  play_video: '播放视频',
  favorite_add: '添加收藏',
  favorite_remove: '取消收藏',
  history_delete: '删除历史',
  history_clear: '清空历史',
  play_record_delete: '删除播放记录',
  play_record_clear: '清空播放记录',
  site_create: '新增站点',
  site_update: '更新站点',
  site_delete: '删除站点',
  site_toggle: '启停站点',
  site_test: '测试站点',
  site_batch_test: '批量测试站点',
  site_sort_mode: '切换排序模式',
  site_reorder: '调整站点顺序',
  config_import: '导入站点配置',
  config_export: '导出站点配置',
  catalog_sync: '同步目录',
  logs_export: '导出日志',
  logs_clear: '清理日志'
}

const formatOperationType = (operationType) =>
  operationType ? operationLabelMap[operationType] || operationType : ''

const statItems = computed(() => [
  { label: '日志总数', value: stats.value.total ?? 0, icon: ['fas', 'list'] },
  { label: '请求日志', value: stats.value.request_count ?? 0, icon: ['fas', 'server'] },
  { label: '操作日志', value: stats.value.operation_count ?? 0, icon: ['fas', 'pen'] },
  { label: '最近错误', value: stats.value.recent_error_count ?? 0, icon: ['fas', 'triangle-exclamation'] },
  { label: '最新时间', value: formatDateTime(stats.value.latest_time) || '-', icon: ['fas', 'clock-rotate-left'] }
])

const detailVisible = computed({
  get: () => Boolean(selectedLog.value),
  set: (value) => {
    if (!value) selectedLog.value = null
  }
})

const selectedLogFields = computed(() => {
  if (!selectedLog.value) return []
  const fields = [
    ['级别', selectedLog.value.level],
    ['类型', typeLabelMap[selectedLog.value.log_type] || selectedLog.value.log_type],
    ['操作', formatOperationType(selectedLog.value.operation_type)],
    ['说明', selectedLog.value.description],
    ['客户端 IP', selectedLog.value.client_ip],
    ['User-Agent', selectedLog.value.user_agent],
    ['日志器', selectedLog.value.logger_name],
    ['消息', selectedLog.value.message],
    ['站点', selectedLog.value.site],
    ['状态码', selectedLog.value.status],
    ['耗时', selectedLog.value.elapsed_ms ? `${selectedLog.value.elapsed_ms}ms` : ''],
    ['数据量', selectedLog.value.data_count],
    ['请求ID', selectedLog.value.request_id],
    ['URL', selectedLog.value.url],
    ['错误', selectedLog.value.error]
  ]
  return fields
    .filter((item) => item[1] !== undefined && item[1] !== null && item[1] !== '')
    .map(([label, value]) => ({ label, value }))
})

const loadStats = async () => {
  const response = await getLogStats()
  stats.value = response.data || {}
}

/**
 * datetime-local 输入值按浏览者本地时区转毫秒时间戳，空值返回 undefined
 */
const toEpochMs = (value) => (value ? new Date(value).getTime() : undefined)

const loadLogs = async () => {
  const response = await querySystemLogs({
    page: pagination.value.page,
    pageSize: pagination.value.page_size,
    logType: filters.logType || undefined,
    level: filters.level || undefined,
    startTime: toEpochMs(filters.startTime),
    endTime: toEpochMs(filters.endTime),
    keyword: filters.keyword || undefined
  })
  logs.value = response.data?.lists || []
  pagination.value = response.data?.pagination || pagination.value
}

const loadPageData = async () => {
  loading.value = true
  error.value = ''
  try {
    await Promise.all([loadStats(), loadLogs()])
  } catch (loadError) {
    error.value = loadError.message
  } finally {
    loading.value = false
  }
}

const handleSearch = () => {
  pagination.value.page = 1
  loadPageData()
}

const handlePageChange = (page) => {
  pagination.value.page = page
  loadPageData()
}

/**
 * 复制当前日志详情为格式化 JSON
 */
const handleCopyLog = async () => {
  if (!selectedLog.value) return
  try {
    await navigator.clipboard.writeText(JSON.stringify(selectedLog.value, null, 2))
    toast.success('日志已复制')
  } catch {
    toast.error('复制失败，请检查剪贴板权限')
  }
}

/**
 * 从 Content-Disposition 响应头解析下载文件名
 */
const parseDispositionFilename = (disposition) => {
  if (!disposition) return ''
  const utf8Match = disposition.match(/filename\*=UTF-8''([^;]+)/i)
  if (utf8Match) return decodeURIComponent(utf8Match[1])
  const plainMatch = disposition.match(/filename="?([^";]+)"?/i)
  return plainMatch ? plainMatch[1] : ''
}

/**
 * 按当前筛选条件导出日志文件
 */
const handleExportLogs = async () => {
  exporting.value = true
  try {
    const response = await exportLogs({
      logType: filters.logType || undefined,
      level: filters.level || undefined,
      startTime: toEpochMs(filters.startTime),
      endTime: toEpochMs(filters.endTime),
      keyword: filters.keyword || undefined,
      exportFormat: exportFormat.value
    })
    const filename =
      parseDispositionFilename(response.headers['content-disposition']) ||
      `logs_export.${exportFormat.value === 'csv' ? 'csv' : 'json'}`
    const objectUrl = URL.createObjectURL(response.data)
    const link = document.createElement('a')
    link.href = objectUrl
    link.download = filename
    document.body.appendChild(link)
    link.click()
    link.remove()
    URL.revokeObjectURL(objectUrl)
    toast.success('日志导出成功')
  } catch (exportError) {
    toast.error(exportError.message || '日志导出失败')
  } finally {
    exporting.value = false
  }
}

/**
 * 确认清理当前日志及轮转备份
 */
const handleConfirmClear = async () => {
  clearLoading.value = true
  error.value = ''
  try {
    await clearLogs({ includeBackups: true })
    selectedLog.value = null
    pagination.value.page = 1
    clearConfirmVisible.value = false
    toast.success('日志已清理')
    await loadPageData()
  } catch (clearError) {
    clearConfirmVisible.value = false
    error.value = clearError.message
  } finally {
    clearLoading.value = false
  }
}

onMounted(() => {
  loadPageData()
})
</script>
