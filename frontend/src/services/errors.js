function formatValidationDetail(detail) {
  if (Array.isArray(detail)) {
    const msgs = detail
      .map((item) => {
        if (!item) return ''
        if (typeof item === 'string') return item
        if (typeof item.msg === 'string') {
          const path = Array.isArray(item.loc) ? item.loc.join('.') : ''
          return path ? `${path}: ${item.msg}` : item.msg
        }
        return ''
      })
      .filter(Boolean)

    if (msgs.length > 0) {
      return msgs.join(' | ')
    }
  }

  if (detail && typeof detail === 'object') {
    if (typeof detail.message === 'string' && detail.message.trim()) return detail.message
    if (typeof detail.msg === 'string' && detail.msg.trim()) return detail.msg
    try {
      return JSON.stringify(detail)
    } catch {
      return ''
    }
  }

  if (typeof detail === 'string' && detail.trim()) {
    return detail
  }

  return ''
}

export function apiErrorMessage(err, fallback = 'Falha na requisição') {
  const detail = err?.response?.data?.detail
  const parsed = formatValidationDetail(detail)
  if (parsed) return parsed

  const message = err?.response?.data?.message || err?.message
  if (typeof message === 'string' && message.trim()) {
    return message
  }

  return fallback
}
