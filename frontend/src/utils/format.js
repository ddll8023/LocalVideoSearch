// 通用格式化工具：时长、计数与时间的展示转换

export function formatDuration(milliseconds) {
  if (!Number.isFinite(milliseconds)) {
    return '-'
  }
  if (milliseconds < 1000) {
    return `${Math.round(milliseconds)}ms`
  }
  return `${(milliseconds / 1000).toFixed(2)}s`
}

export function formatCount(value) {
  if (!Number.isFinite(value)) {
    return '0'
  }
  return new Intl.NumberFormat('zh-CN').format(value)
}

/**
 * 将毫秒时间戳或 ISO 时间字符串格式化为浏览者本地时间（YYYY-MM-DD HH:mm:ss）
 * 后端时间字段统一为 epoch 毫秒，ISO 字符串仅用于兼容历史日志条目
 */
export function formatDateTime(value) {
  if (value === null || value === undefined || value === '') {
    return ''
  }
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) {
    return ''
  }
  const pad = (part) => String(part).padStart(2, '0')
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())} ${pad(date.getHours())}:${pad(date.getMinutes())}:${pad(date.getSeconds())}`
}

/**
 * 将趋势桶起点毫秒时间戳格式化为浏览者本地小时标签（MM-dd HH:00）
 */
export function formatHourLabel(value) {
  if (value === null || value === undefined || value === '') {
    return ''
  }
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) {
    return ''
  }
  const pad = (part) => String(part).padStart(2, '0')
  return `${pad(date.getMonth() + 1)}-${pad(date.getDate())} ${pad(date.getHours())}:00`
}
