'use client'

import { useState } from 'react'
import { motion } from 'framer-motion'
import { getExportUrl, filenameFromResponse } from '@/lib/api'

interface ExportButtonProps {
  searchId: string
}

export default function ExportButton({ searchId }: ExportButtonProps) {
  const [loading, setLoading] = useState<'xlsx' | 'csv' | null>(null)

  const handleExport = async (format: 'xlsx' | 'csv') => {
    setLoading(format)
    try {
      const url = getExportUrl(searchId, format)
      const res = await fetch(url)
      if (!res.ok) {
        let message = 'Export failed'
        try {
          const body = await res.json()
          if (body?.detail) message = String(body.detail)
        } catch {
          // ignore non-JSON error bodies
        }
        throw new Error(message)
      }
      const blob = await res.blob()
      const a = document.createElement('a')
      a.href = URL.createObjectURL(blob)
      a.download = filenameFromResponse(res, `leads_export.${format}`)
      a.click()
      URL.revokeObjectURL(a.href)
    } finally {
      setLoading(null)
    }
  }

  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.95 }}
      animate={{ opacity: 1, scale: 1 }}
      transition={{ duration: 0.3 }}
      className="flex items-center gap-3"
    >
      <span className="text-xs text-[#8A8A9A] uppercase tracking-wide">Export:</span>

      <button
        onClick={() => handleExport('xlsx')}
        disabled={loading !== null}
        className="flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-semibold transition-all disabled:opacity-50 disabled:cursor-not-allowed"
        style={{ background: 'linear-gradient(135deg, #6C63FF, #5A52E0)', color: '#fff' }}
      >
        {loading === 'xlsx' ? (
          <span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
        ) : (
          <span>📊</span>
        )}
        Excel
      </button>

      <button
        onClick={() => handleExport('csv')}
        disabled={loading !== null}
        className="flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-semibold transition-all disabled:opacity-50 disabled:cursor-not-allowed"
        style={{
          background: 'rgba(0,210,160,0.15)',
          color: '#00D2A0',
          border: '1px solid rgba(0,210,160,0.3)',
        }}
      >
        {loading === 'csv' ? (
          <span className="w-4 h-4 border-2 border-[#00D2A0]/30 border-t-[#00D2A0] rounded-full animate-spin" />
        ) : (
          <span>📄</span>
        )}
        CSV
      </button>
    </motion.div>
  )
}
