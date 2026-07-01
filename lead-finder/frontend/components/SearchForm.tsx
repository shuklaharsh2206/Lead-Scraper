'use client'

import { useEffect, useState } from 'react'
import { motion } from 'framer-motion'
import { fetchSources } from '@/lib/api'
import StopButton from '@/components/StopButton'

interface Source {
  id: string
  name: string
}

interface SearchFormProps {
  onSearch: (params: {
    source_id: string
    keyword: string
    location: string
    radius?: string
    total: number
  }) => void
  onStop?: () => void
  isSearching: boolean
  canStop?: boolean
}

const RADIUS_OPTIONS = ['1km', '5km', '10km', '25km', '50km']
const TOTAL_OPTIONS = [10, 25, 50, 100, 200]

export default function SearchForm({ onSearch, onStop, isSearching, canStop }: SearchFormProps) {
  const [sources, setSources] = useState<Source[]>([])
  const [sourceId, setSourceId] = useState('google_maps')
  const [keyword, setKeyword] = useState('')
  const [location, setLocation] = useState('')
  const [radius, setRadius] = useState('10km')
  const [total, setTotal] = useState(50)

  useEffect(() => {
    fetchSources()
      .then((data) => {
        setSources(data)
        if (data.length > 0) setSourceId(data[0].id)
      })
      .catch(() => setSources([{ id: 'google_maps', name: 'Google Maps' }]))
  }, [])

  const isGoogleMaps = sourceId === 'google_maps'

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (!keyword.trim() || !location.trim()) return
    onSearch({
      source_id: sourceId,
      keyword,
      location,
      radius: isGoogleMaps ? radius : undefined,
      total,
    })
  }

  const inputClass =
    'bg-white/5 border border-white/10 rounded-lg px-4 py-3 text-[#F0F0F5] placeholder-[#8A8A9A] focus:outline-none focus:border-[#6C63FF] transition-colors w-full'

  const selectClass =
    'bg-[#0A0A0F] border border-white/10 rounded-lg px-4 py-3 text-[#F0F0F5] focus:outline-none focus:border-[#6C63FF] transition-colors cursor-pointer'

  return (
    <motion.form
      onSubmit={handleSubmit}
      initial={{ opacity: 0, y: -10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4 }}
      className="w-full"
    >
      <div
        className="rounded-2xl p-6"
        style={{
          background: 'rgba(255,255,255,0.04)',
          border: '1px solid rgba(255,255,255,0.08)',
        }}
      >
        <div className={`grid grid-cols-1 md:grid-cols-2 ${isGoogleMaps ? 'lg:grid-cols-4' : 'lg:grid-cols-3'} gap-4 mb-4`}>
          {/* Source */}
          <div className="flex flex-col gap-1">
            <label className="text-xs text-[#8A8A9A] uppercase tracking-wide">Source</label>
            <select
              value={sourceId}
              onChange={(e) => setSourceId(e.target.value)}
              className={selectClass}
              disabled={isSearching}
            >
              {sources.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.name}
                </option>
              ))}
            </select>
          </div>

          {/* Keyword */}
          <div className="flex flex-col gap-1">
            <label className="text-xs text-[#8A8A9A] uppercase tracking-wide">Keyword</label>
            <input
              type="text"
              placeholder="e.g. coffee shops"
              value={keyword}
              onChange={(e) => setKeyword(e.target.value)}
              className={inputClass}
              disabled={isSearching}
              required
            />
          </div>

          {/* Location */}
          <div className="flex flex-col gap-1">
            <label className="text-xs text-[#8A8A9A] uppercase tracking-wide">Location</label>
            <input
              type="text"
              placeholder="e.g. Delhi, India"
              value={location}
              onChange={(e) => setLocation(e.target.value)}
              className={inputClass}
              disabled={isSearching}
              required
            />
          </div>

          {/* Radius — Google Maps only */}
          {isGoogleMaps && (
            <div className="flex flex-col gap-1">
              <label className="text-xs text-[#8A8A9A] uppercase tracking-wide">Radius</label>
              <select
                value={radius}
                onChange={(e) => setRadius(e.target.value)}
                className={selectClass}
                disabled={isSearching}
              >
                {RADIUS_OPTIONS.map((r) => (
                  <option key={r} value={r}>{r}</option>
                ))}
              </select>
            </div>
          )}
        </div>

        {/* Total + Submit row */}
        <div className="flex flex-col sm:flex-row gap-4 items-end">
          <div className="flex flex-col gap-1">
            <label className="text-xs text-[#8A8A9A] uppercase tracking-wide">Max Results</label>
            <select
              value={total}
              onChange={(e) => setTotal(Number(e.target.value))}
              className={selectClass}
              disabled={isSearching}
            >
              {TOTAL_OPTIONS.map((t) => (
                <option key={t} value={t}>{t} leads</option>
              ))}
            </select>
          </div>

          <div className="flex flex-1 gap-3 w-full">
            <motion.button
              type="submit"
              disabled={isSearching || !keyword.trim() || !location.trim()}
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.98 }}
              className="flex-1 py-3 px-8 rounded-lg font-semibold text-white transition-all disabled:opacity-50 disabled:cursor-not-allowed"
              style={{ background: 'linear-gradient(135deg, #6C63FF, #5A52E0)' }}
            >
              {isSearching ? (
                <span className="flex items-center justify-center gap-2">
                  <span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                  Searching...
                </span>
              ) : (
                'Find Leads'
              )}
            </motion.button>

            {isSearching && onStop && (
              <StopButton onClick={onStop} disabled={!canStop} />
            )}
          </div>
        </div>
      </div>
    </motion.form>
  )
}
