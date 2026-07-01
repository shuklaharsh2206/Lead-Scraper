'use client'

import { useState, useMemo } from 'react'
import { motion, AnimatePresence } from 'framer-motion'

export interface Lead {
  id: string
  source?: string | null
  source_url?: string | null
  name?: string | null
  address?: string | null
  phone_number?: string | null
  website?: string | null
  domain?: string | null
  category?: string | null
  location?: string | null
  reviews_count?: number | null
  reviews_average?: number | null
  latitude?: number | null
  longitude?: number | null
}

interface LeadsGridProps {
  leads: Lead[]
}

type SortKey = keyof Lead
type SortDir = 'asc' | 'desc'

const PAGE_SIZE = 25

const SOURCE_COLORS: Record<string, string> = {
  'Google Maps': '#6C63FF',
  JustDial: '#00D2A0',
}

export default function LeadsGrid({ leads }: LeadsGridProps) {
  const [search, setSearch] = useState('')
  const [sortKey, setSortKey] = useState<SortKey>('name')
  const [sortDir, setSortDir] = useState<SortDir>('asc')
  const [page, setPage] = useState(1)

  const filtered = useMemo(() => {
    const q = search.toLowerCase()
    return leads.filter(
      (l) =>
        !q ||
        [l.name, l.address, l.phone_number, l.website, l.category, l.location, l.source]
          .some((v) => v?.toLowerCase().includes(q))
    )
  }, [leads, search])

  const sorted = useMemo(() => {
    return [...filtered].sort((a, b) => {
      const av = a[sortKey] ?? ''
      const bv = b[sortKey] ?? ''
      if (av < bv) return sortDir === 'asc' ? -1 : 1
      if (av > bv) return sortDir === 'asc' ? 1 : -1
      return 0
    })
  }, [filtered, sortKey, sortDir])

  const totalPages = Math.max(1, Math.ceil(sorted.length / PAGE_SIZE))
  const paginated = sorted.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE)

  const handleSort = (key: SortKey) => {
    if (sortKey === key) {
      setSortDir((d) => (d === 'asc' ? 'desc' : 'asc'))
    } else {
      setSortKey(key)
      setSortDir('asc')
    }
    setPage(1)
  }

  const handleSearch = (val: string) => {
    setSearch(val)
    setPage(1)
  }

  const SortIcon = ({ col }: { col: SortKey }) => {
    if (sortKey !== col) return <span className="text-white/20 ml-1">↕</span>
    return <span className="ml-1" style={{ color: '#6C63FF' }}>{sortDir === 'asc' ? '↑' : '↓'}</span>
  }

  const thClass = 'px-4 py-3 text-left text-xs font-semibold text-[#8A8A9A] uppercase tracking-wide cursor-pointer select-none hover:text-[#F0F0F5] transition-colors whitespace-nowrap'
  const tdClass = 'px-4 py-3 text-sm text-[#F0F0F5] max-w-[180px] truncate'

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4 }}
      className="w-full rounded-2xl overflow-hidden"
      style={{ border: '1px solid rgba(255,255,255,0.08)' }}
    >
      {/* Toolbar */}
      <div
        className="flex flex-col sm:flex-row gap-3 items-start sm:items-center justify-between p-4"
        style={{ borderBottom: '1px solid rgba(255,255,255,0.08)', background: 'rgba(255,255,255,0.03)' }}
      >
        <input
          type="text"
          placeholder="Search leads..."
          value={search}
          onChange={(e) => handleSearch(e.target.value)}
          className="bg-white/5 border border-white/10 rounded-lg px-4 py-2 text-sm text-[#F0F0F5] placeholder-[#8A8A9A] focus:outline-none focus:border-[#6C63FF] transition-colors w-full sm:w-72"
        />
        <span className="text-xs text-[#8A8A9A] whitespace-nowrap">
          {filtered.length} of {leads.length} results
        </span>
      </div>

      {/* Table */}
      <div className="overflow-x-auto">
        <table className="w-full" style={{ background: 'rgba(255,255,255,0.02)' }}>
          <thead style={{ borderBottom: '1px solid rgba(255,255,255,0.06)' }}>
            <tr>
              <th className={thClass} onClick={() => handleSort('source')}>Source <SortIcon col="source" /></th>
              <th className={thClass} onClick={() => handleSort('name')}>Name <SortIcon col="name" /></th>
              <th className={thClass} onClick={() => handleSort('phone_number')}>Phone <SortIcon col="phone_number" /></th>
              <th className={thClass} onClick={() => handleSort('website')}>Website <SortIcon col="website" /></th>
              <th className={thClass} onClick={() => handleSort('address')}>Address <SortIcon col="address" /></th>
              <th className={thClass} onClick={() => handleSort('category')}>Category <SortIcon col="category" /></th>
              <th className={thClass} onClick={() => handleSort('reviews_average')}>Rating <SortIcon col="reviews_average" /></th>
              <th className={thClass} onClick={() => handleSort('reviews_count')}>Reviews <SortIcon col="reviews_count" /></th>
              <th className={thClass}>Link</th>
            </tr>
          </thead>
          <tbody>
            <AnimatePresence mode="popLayout">
              {paginated.map((lead, i) => (
                <motion.tr
                  key={lead.id}
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  exit={{ opacity: 0 }}
                  transition={{ duration: 0.15, delay: i * 0.02 }}
                  className="border-b border-white/5 hover:bg-white/5 transition-colors"
                >
                  {/* Source badge */}
                  <td className="px-4 py-3">
                    <span
                      className="px-2 py-1 rounded-full text-xs font-semibold whitespace-nowrap"
                      style={{
                        background: `${SOURCE_COLORS[lead.source ?? ''] ?? '#6C63FF'}22`,
                        color: SOURCE_COLORS[lead.source ?? ''] ?? '#6C63FF',
                        border: `1px solid ${SOURCE_COLORS[lead.source ?? ''] ?? '#6C63FF'}44`,
                      }}
                    >
                      {lead.source ?? '—'}
                    </span>
                  </td>
                  <td className={tdClass} title={lead.name ?? ''}>{lead.name ?? '—'}</td>
                  <td className={tdClass}>
                    {lead.phone_number ? (
                      <a href={`tel:${lead.phone_number}`} className="hover:text-[#6C63FF] transition-colors">
                        {lead.phone_number}
                      </a>
                    ) : '—'}
                  </td>
                  <td className={tdClass}>
                    {lead.website ? (
                      <a
                        href={lead.website}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="hover:text-[#6C63FF] transition-colors truncate block max-w-[160px]"
                        title={lead.website}
                      >
                        {lead.domain ?? lead.website}
                      </a>
                    ) : '—'}
                  </td>
                  <td className={tdClass} title={lead.address ?? ''}>{lead.address ?? '—'}</td>
                  <td className={tdClass}>{lead.category ?? '—'}</td>
                  <td className="px-4 py-3 text-sm">
                    {lead.reviews_average ? (
                      <span className="flex items-center gap-1">
                        <span style={{ color: '#00D2A0' }}>{lead.reviews_average.toFixed(1)}</span>
                        <span className="text-[#8A8A9A] text-xs">★</span>
                      </span>
                    ) : '—'}
                  </td>
                  <td className="px-4 py-3 text-sm text-[#8A8A9A]">
                    {lead.reviews_count?.toLocaleString() ?? '—'}
                  </td>
                  <td className="px-4 py-3">
                    {lead.source_url ? (
                      <a
                        href={lead.source_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="text-xs px-2 py-1 rounded-lg transition-colors"
                        style={{ background: 'rgba(108,99,255,0.15)', color: '#6C63FF' }}
                      >
                        View
                      </a>
                    ) : '—'}
                  </td>
                </motion.tr>
              ))}
            </AnimatePresence>

            {paginated.length === 0 && (
              <tr>
                <td colSpan={9} className="px-4 py-12 text-center text-[#8A8A9A] text-sm">
                  No leads found matching your search.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      {/* Pagination */}
      {totalPages > 1 && (
        <div
          className="flex items-center justify-between px-4 py-3"
          style={{ borderTop: '1px solid rgba(255,255,255,0.08)', background: 'rgba(255,255,255,0.02)' }}
        >
          <button
            onClick={() => setPage((p) => Math.max(1, p - 1))}
            disabled={page === 1}
            className="px-3 py-1 rounded-lg text-sm disabled:opacity-30 transition-colors hover:bg-white/10 text-[#F0F0F5]"
          >
            ← Prev
          </button>
          <span className="text-xs text-[#8A8A9A]">
            Page {page} of {totalPages}
          </span>
          <button
            onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
            disabled={page === totalPages}
            className="px-3 py-1 rounded-lg text-sm disabled:opacity-30 transition-colors hover:bg-white/10 text-[#F0F0F5]"
          >
            Next →
          </button>
        </div>
      )}
    </motion.div>
  )
}
