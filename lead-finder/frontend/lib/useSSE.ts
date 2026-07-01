'use client'

import { useEffect, useRef, useState, useCallback } from 'react'
import { getProgressUrl, getCrawlProgressUrl, getPipelineProgressUrl } from '@/lib/api'

export interface ProgressEvent {
  percent: number
  status: string
  found: number
}

export type SSEState = 'idle' | 'connecting' | 'streaming' | 'completed' | 'error'

interface UseSSEOptions {
  onLead?: (lead: any) => void
  mode?: 'search' | 'crawl' | 'pipeline'
}

export function useSSE(jobId: string | null, options?: UseSSEOptions) {
  const mode = options?.mode ?? 'search'
  const [progress, setProgress] = useState<ProgressEvent>({ percent: 0, status: '', found: 0 })
  const [state, setState] = useState<SSEState>('idle')
  const esRef = useRef<EventSource | null>(null)
  const displayFoundRef = useRef(0)
  const [displayFound, setDisplayFound] = useState(0)
  const animFrameRef = useRef<number | null>(null)
  const onLeadRef = useRef(options?.onLead)
  onLeadRef.current = options?.onLead

  const animateTo = (target: number) => {
    if (animFrameRef.current) cancelAnimationFrame(animFrameRef.current)
    const step = () => {
      setDisplayFound((prev) => {
        if (prev >= target) return target
        const next = prev + Math.ceil((target - prev) / 6)
        displayFoundRef.current = next
        if (next < target) animFrameRef.current = requestAnimationFrame(step)
        return next
      })
    }
    animFrameRef.current = requestAnimationFrame(step)
  }

  useEffect(() => {
    if (!jobId) {
      setState('idle')
      setProgress({ percent: 0, status: '', found: 0 })
      setDisplayFound(0)
      displayFoundRef.current = 0
      return
    }

    setState('connecting')
    const url =
      mode === 'crawl'
        ? getCrawlProgressUrl(jobId)
        : mode === 'pipeline'
          ? getPipelineProgressUrl(jobId)
          : getProgressUrl(jobId)
    const es = new EventSource(url)
    esRef.current = es

    es.addEventListener('progress', (e) => {
      try {
        const data: ProgressEvent = JSON.parse(e.data)
        setState('streaming')
        setProgress(data)
        animateTo(data.found)
      } catch {
        // ignore
      }
    })

    es.addEventListener('lead', (e) => {
      try {
        const lead = JSON.parse(e.data)
        onLeadRef.current?.(lead)
      } catch {
        // ignore
      }
    })

    es.addEventListener('done', () => {
      setState('completed')
      es.close()
    })

    es.onerror = () => {
      setState((prev) => (prev === 'completed' ? 'completed' : 'error'))
      es.close()
    }

    return () => {
      es.close()
      if (animFrameRef.current) cancelAnimationFrame(animFrameRef.current)
    }
  }, [jobId, mode])

  const disconnect = useCallback(() => {
    esRef.current?.close()
    esRef.current = null
    if (animFrameRef.current) cancelAnimationFrame(animFrameRef.current)
  }, [])

  return { progress, state, displayFound, disconnect }
}
