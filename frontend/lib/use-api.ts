'use client'

import {useEffect, useState} from 'react'
import {request} from './api'

export function useApi<T>(path: string | null, revision = 0) {
  const key = path ? `${revision}:${path}` : null
  const [state, setState] = useState<{key: string; data?: T; error?: string}>()
  useEffect(() => {
    if (!path || key === null) return
    const controller = new AbortController()
    request<T>(path, {signal: controller.signal}).then(data => {
      if (!controller.signal.aborted) setState({key, data})
    }).catch((error: Error) => {
      if (!controller.signal.aborted) setState({key, error: error.message})
    })
    return () => controller.abort()
  }, [path, key])
  return {data: state?.key === key ? state?.data : undefined,
    error: state?.key === key ? state?.error : undefined, loading: key !== null && state?.key !== key}
}
