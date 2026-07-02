'use client'

import { useState } from 'react'
import { getPipelineExportUrl, filenameFromResponse } from '@/lib/api'

interface PipelineExportButtonProps {
  jobId: string
}

export default function PipelineExportButton({ jobId }: PipelineExportButtonProps) {
  const [loading, setLoading] = useState<'xlsx' | 'csv' | null>(null)

  const handleExport = async (format: 'xlsx' | 'csv') => {
    setLoading(format)
    try {
      const res = await fetch(getPipelineExportUrl(jobId, format))
      if (!res.ok) throw new Error('Export failed')
      const blob = await res.blob()
      const a = document.createElement('a')
      a.href = URL.createObjectURL(blob)
      a.download = filenameFromResponse(res, `decision_makers.${format}`)
      a.click()
      URL.revokeObjectURL(a.href)
    } finally {
      setLoading(null)
    }
  }

  return (
    <div className="flex items-center gap-3">
      <span className="text-xs text-[#8A8A9A] uppercase tracking-wide">Export:</span>
      <button
        onClick={() => handleExport('xlsx')}
        disabled={loading !== null}
        className="px-4 py-2 rounded-lg text-sm font-semibold text-white disabled:opacity-50"
        style={{ background: 'linear-gradient(135deg, #6C63FF, #5A52E0)' }}
      >
        {loading === 'xlsx' ? '...' : 'Excel'}
      </button>
      <button
        onClick={() => handleExport('csv')}
        disabled={loading !== null}
        className="px-4 py-2 rounded-lg text-sm font-semibold disabled:opacity-50"
        style={{
          background: 'rgba(0,210,160,0.15)',
          color: '#00D2A0',
          border: '1px solid rgba(0,210,160,0.3)',
        }}
      >
        {loading === 'csv' ? '...' : 'CSV'}
      </button>
    </div>
  )
}
