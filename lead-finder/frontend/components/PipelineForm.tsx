'use client'

import { useState } from 'react'
import StopButton from '@/components/StopButton'

export interface PipelineParams {
  keyword: string
  location: string
  total: number
}

interface PipelineFormProps {
  onStart: (params: PipelineParams) => void
  onStop: () => void
  isRunning: boolean
  canStop: boolean
}

const TOTAL_OPTIONS = [10, 20, 50]

export default function PipelineForm({ onStart, onStop, isRunning, canStop }: PipelineFormProps) {
  const [keyword, setKeyword] = useState('')
  const [location, setLocation] = useState('')
  const [total, setTotal] = useState(20)

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (!keyword.trim() || !location.trim() || isRunning) return
    onStart({ keyword: keyword.trim(), location: location.trim(), total })
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="rounded-2xl p-6 flex flex-col gap-5"
      style={{
        background: 'rgba(255,255,255,0.04)',
        border: '1px solid rgba(255,255,255,0.08)',
      }}
    >
      <div>
        <h2 className="text-lg font-semibold text-[#F0F0F5]">Decision Makers</h2>
        <p className="text-sm text-[#8A8A9A] mt-1">
          Find owners, founders &amp; directors via Google + LinkedIn, then enrich with website contacts.
          Profiles are read from Google results (no LinkedIn login needed).
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="flex flex-col gap-2">
          <label className="text-xs text-[#8A8A9A] uppercase tracking-wide">Keyword</label>
          <input
            value={keyword}
            onChange={(e) => setKeyword(e.target.value)}
            placeholder="e.g. interior designer"
            disabled={isRunning}
            className="px-4 py-3 rounded-lg text-sm bg-[#12121A] border border-white/10 text-[#F0F0F5] outline-none focus:border-[#6C63FF]"
          />
        </div>
        <div className="flex flex-col gap-2">
          <label className="text-xs text-[#8A8A9A] uppercase tracking-wide">Location</label>
          <input
            value={location}
            onChange={(e) => setLocation(e.target.value)}
            placeholder="e.g. Noida"
            disabled={isRunning}
            className="px-4 py-3 rounded-lg text-sm bg-[#12121A] border border-white/10 text-[#F0F0F5] outline-none focus:border-[#6C63FF]"
          />
        </div>
        <div className="flex flex-col gap-2">
          <label className="text-xs text-[#8A8A9A] uppercase tracking-wide">Decision makers</label>
          <select
            value={total}
            onChange={(e) => setTotal(Number(e.target.value))}
            disabled={isRunning}
            className="px-4 py-3 rounded-lg text-sm bg-[#12121A] border border-white/10 text-[#F0F0F5] outline-none focus:border-[#6C63FF]"
          >
            {TOTAL_OPTIONS.map((n) => (
              <option key={n} value={n}>
                {n} leads
              </option>
            ))}
          </select>
        </div>
      </div>

      <p className="text-xs text-[#8A8A9A]">
        Google query: <span className="text-[#C8C8D4]">site:linkedin.com/in/ &quot;{keyword || 'keyword'}&quot; &quot;{location || 'location'}&quot;</span>
      </p>

      <div className="flex flex-wrap gap-3">
        <button
          type="submit"
          disabled={isRunning || !keyword.trim() || !location.trim()}
          className="px-6 py-3 rounded-lg font-semibold text-sm text-white disabled:opacity-50"
          style={{ background: 'linear-gradient(135deg, #6C63FF, #5A52E0)' }}
        >
          {isRunning ? 'Running...' : 'Find Decision Makers'}
        </button>
        {isRunning && canStop && <StopButton onClick={onStop} />}
      </div>
    </form>
  )
}
