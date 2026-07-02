'use client'

import { useEffect, useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import {
  fetchAllLeads,
  fetchLeadFilterOptions,
  getAllLeadsExportUrl,
  filenameFromResponse,
  AllLead,
} from '@/lib/api'

const PAGE_SIZE_OPTIONS = [25, 50, 100, 200]

type SortKey =
  | 'name'
  | 'phone_number'
  | 'website'
  | 'address'
  | 'category'
  | 'location'
  | 'source'
  | 'reviews_average'
  | 'reviews_count'
  | 'created_at'

const SOURCE_COLORS: Record<string, string> = {
  'Google Maps': '#6C63FF',
  JustDial: '#00D2A0',
  justdial: '#00D2A0',
  IndiaMART: '#FFB800',
  indiamart: '#FFB800',
  Sulekha: '#FF6B9D',
}

export default function LeadDatabase() {
  const [sources, setSources] = useState<string[]>([])
  const [sourceId, setSourceId] = useState('')
  const [keyword, setKeyword] = useState('')
  const [location, setLocation] = useState('')
  const [hasPhone, setHasPhone] = useState(false)
  const [hasWebsite, setHasWebsite] = useState(false)
  const [q, setQ] = useState('')

  const [sortBy, setSortBy] = useState<SortKey>('created_at')
  const [sortDir, setSortDir] = useState<'asc' | 'desc'>('desc')
  const [page, setPage] = useState(1)
  const [pageSize, setPageSize] = useState(50)

  const [leads, setLeads] = useState<AllLead[]>([])
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [exporting, setExporting] = useState<'xlsx' | 'csv' | null>(null)

  useEffect(() => {
    fetchLeadFilterOptions()
      .then((data) => setSources(data.sources))
      .catch(() => setSources([]))
  }, [])

  // Any filter/sort/page-size change jumps back to page 1.
  useEffect(() => {
    setPage(1)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sourceId, keyword, location, hasPhone, hasWebsite, q, sortBy, sortDir, pageSize])

  // Debounced fetch — reacts to every filter/sort/page change, including the
  // page resets triggered by the effect above.
  useEffect(() => {
    const handle = setTimeout(() => {
      setLoading(true)
      setError(null)
      fetchAllLeads({
        source_id: sourceId || undefined,
        keyword: keyword || undefined,
        location: location || undefined,
        has_phone: hasPhone,
        has_website: hasWebsite,
        q: q || undefined,
        sort_by: sortBy,
        sort_dir: sortDir,
        page,
        page_size: pageSize,
      })
        .then((data) => {
          setLeads(data.leads)
          setTotal(data.total)
        })
        .catch(() => setError('Failed to load leads.'))
        .finally(() => setLoading(false))
    }, 300)
    return () => clearTimeout(handle)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sourceId, keyword, location, hasPhone, hasWebsite, q, sortBy, sortDir, page, pageSize])

  const handleSort = (key: SortKey) => {
    if (sortBy === key) {
      setSortDir((d) => (d === 'asc' ? 'desc' : 'asc'))
    } else {
      setSortBy(key)
      setSortDir('asc')
    }
  }

  const handleReset = () => {
    setSourceId('')
    setKeyword('')
    setLocation('')
    setHasPhone(false)
    setHasWebsite(false)
    setQ('')
  }

  const handleExport = async (format: 'xlsx' | 'csv') => {
    setExporting(format)
    try {
      const url = getAllLeadsExportUrl(
        {
          source_id: sourceId || undefined,
          keyword: keyword || undefined,
          location: location || undefined,
          has_phone: hasPhone,
          has_website: hasWebsite,
          q: q || undefined,
        },
        format
      )
      const res = await fetch(url)
      if (!res.ok) throw new Error('Export failed')
      const blob = await res.blob()
      const a = document.createElement('a')
      a.href = URL.createObjectURL(blob)
      a.download = filenameFromResponse(res, `all_leads.${format}`)
      a.click()
      URL.revokeObjectURL(a.href)
    } catch {
      setError('Export failed.')
    } finally {
      setExporting(null)
    }
  }

  const totalPages = Math.max(1, Math.ceil(total / pageSize))

  const inputClass =
    'bg-white/5 border border-white/10 rounded-lg px-4 py-2.5 text-sm text-[#F0F0F5] placeholder-[#8A8A9A] focus:outline-none focus:border-[#6C63FF] transition-colors w-full'
  const selectClass =
    'bg-[#0A0A0F] border border-white/10 rounded-lg px-4 py-2.5 text-sm text-[#F0F0F5] focus:outline-none focus:border-[#6C63FF] transition-colors cursor-pointer'
  const thClass =
    'px-4 py-3 text-left text-xs font-semibold text-[#8A8A9A] uppercase tracking-wide cursor-pointer select-none hover:text-[#F0F0F5] transition-colors whitespace-nowrap'
  const tdClass = 'px-4 py-3 text-sm text-[#F0F0F5] max-w-[180px] truncate'

  const SortIcon = ({ col }: { col: SortKey }) => {
    if (sortBy !== col) return <span className="text-white/20 ml-1">↕</span>
    return (
      <span className="ml-1" style={{ color: '#6C63FF' }}>
        {sortDir === 'asc' ? '↑' : '↓'}
      </span>
    )
  }

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4 }}
      className="flex flex-col gap-4"
    >
      {/* Filter bar */}
      <div
        className="rounded-2xl p-6"
        style={{ background: 'rgba(255,255,255,0.04)', border: '1px solid rgba(255,255,255,0.08)' }}
      >
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-4">
          <div className="flex flex-col gap-1">
            <label className="text-xs text-[#8A8A9A] uppercase tracking-wide">Source</label>
            <select value={sourceId} onChange={(e) => setSourceId(e.target.value)} className={selectClass}>
              <option value="">All sources</option>
              {sources.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </div>

          <div className="flex flex-col gap-1">
            <label className="text-xs text-[#8A8A9A] uppercase tracking-wide">Keyword</label>
            <input
              type="text"
              placeholder="e.g. hotel"
              value={keyword}
              onChange={(e) => setKeyword(e.target.value)}
              className={inputClass}
            />
          </div>

          <div className="flex flex-col gap-1">
            <label className="text-xs text-[#8A8A9A] uppercase tracking-wide">Location</label>
            <input
              type="text"
              placeholder="e.g. Delhi"
              value={location}
              onChange={(e) => setLocation(e.target.value)}
              className={inputClass}
            />
          </div>

          <div className="flex flex-col gap-1">
            <label className="text-xs text-[#8A8A9A] uppercase tracking-wide">Search</label>
            <input
              type="text"
              placeholder="Name, phone, website..."
              value={q}
              onChange={(e) => setQ(e.target.value)}
              className={inputClass}
            />
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-4">
          <label className="flex items-center gap-2 text-sm text-[#F0F0F5] cursor-pointer">
            <input
              type="checkbox"
              checked={hasPhone}
              onChange={(e) => setHasPhone(e.target.checked)}
              className="accent-[#6C63FF]"
            />
            Has phone
          </label>
          <label className="flex items-center gap-2 text-sm text-[#F0F0F5] cursor-pointer">
            <input
              type="checkbox"
              checked={hasWebsite}
              onChange={(e) => setHasWebsite(e.target.checked)}
              className="accent-[#6C63FF]"
            />
            Has website
          </label>

          <button
            type="button"
            onClick={handleReset}
            className="text-sm text-[#8A8A9A] hover:text-[#F0F0F5] transition-colors ml-auto"
          >
            Reset filters
          </button>

          <div className="flex items-center gap-2">
            <button
              onClick={() => handleExport('xlsx')}
              disabled={exporting !== null || total === 0}
              className="flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-semibold transition-all disabled:opacity-50 disabled:cursor-not-allowed"
              style={{ background: 'linear-gradient(135deg, #6C63FF, #5A52E0)', color: '#fff' }}
            >
              {exporting === 'xlsx' ? (
                <span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
              ) : (
                <span>📊</span>
              )}
              Excel
            </button>
            <button
              onClick={() => handleExport('csv')}
              disabled={exporting !== null || total === 0}
              className="flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-semibold transition-all disabled:opacity-50 disabled:cursor-not-allowed"
              style={{ background: 'rgba(0,210,160,0.15)', color: '#00D2A0', border: '1px solid rgba(0,210,160,0.3)' }}
            >
              {exporting === 'csv' ? (
                <span className="w-4 h-4 border-2 border-[#00D2A0]/30 border-t-[#00D2A0] rounded-full animate-spin" />
              ) : (
                <span>📄</span>
              )}
              CSV
            </button>
          </div>
        </div>
      </div>

      {error && (
        <div
          className="rounded-xl px-5 py-4 text-sm"
          style={{ background: 'rgba(255,80,80,0.1)', border: '1px solid rgba(255,80,80,0.25)', color: '#ff6b6b' }}
        >
          {error}
        </div>
      )}

      {/* Table */}
      <div className="rounded-2xl overflow-hidden" style={{ border: '1px solid rgba(255,255,255,0.08)' }}>
        <div
          className="flex items-center justify-between px-4 py-3"
          style={{ borderBottom: '1px solid rgba(255,255,255,0.08)', background: 'rgba(255,255,255,0.03)' }}
        >
          <span className="text-xs text-[#8A8A9A]">
            {total.toLocaleString()} lead{total === 1 ? '' : 's'} across all searches
          </span>
          <div className="flex items-center gap-2">
            <span className="text-xs text-[#8A8A9A]">Rows per page</span>
            <select
              value={pageSize}
              onChange={(e) => {
                setPageSize(Number(e.target.value))
                setPage(1)
              }}
              className={selectClass}
            >
              {PAGE_SIZE_OPTIONS.map((n) => (
                <option key={n} value={n}>
                  {n}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full" style={{ background: 'rgba(255,255,255,0.02)' }}>
            <thead style={{ borderBottom: '1px solid rgba(255,255,255,0.06)' }}>
              <tr>
                <th className={thClass} onClick={() => handleSort('source')}>Source <SortIcon col="source" /></th>
                <th className={thClass} onClick={() => handleSort('name')}>Name <SortIcon col="name" /></th>
                <th className={thClass}>Link</th>
                <th className={thClass} onClick={() => handleSort('phone_number')}>Phone <SortIcon col="phone_number" /></th>
                <th className={thClass} onClick={() => handleSort('website')}>Website <SortIcon col="website" /></th>
                <th className={thClass} onClick={() => handleSort('address')}>Address <SortIcon col="address" /></th>
                <th className={thClass} onClick={() => handleSort('category')}>Keyword <SortIcon col="category" /></th>
                <th className={thClass} onClick={() => handleSort('location')}>Location <SortIcon col="location" /></th>
                <th className={thClass} onClick={() => handleSort('created_at')}>Added <SortIcon col="created_at" /></th>
              </tr>
            </thead>
            <tbody>
              <AnimatePresence mode="popLayout">
                {leads.map((lead, i) => (
                  <motion.tr
                    key={lead.id}
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    exit={{ opacity: 0 }}
                    transition={{ duration: 0.15, delay: i * 0.01 }}
                    className="border-b border-white/5 hover:bg-white/5 transition-colors"
                  >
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
                    <td className="px-4 py-3">
                      {lead.source_url ? (
                        <a
                          href={lead.source_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="text-xs px-2 py-1 rounded-lg transition-colors whitespace-nowrap"
                          style={{ background: 'rgba(108,99,255,0.15)', color: '#6C63FF' }}
                        >
                          View
                        </a>
                      ) : '—'}
                    </td>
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
                    <td className={tdClass}>{lead.location ?? '—'}</td>
                    <td className="px-4 py-3 text-sm text-[#8A8A9A] whitespace-nowrap">
                      {lead.created_at ? new Date(lead.created_at).toLocaleDateString() : '—'}
                    </td>
                  </motion.tr>
                ))}
              </AnimatePresence>

              {!loading && leads.length === 0 && (
                <tr>
                  <td colSpan={9} className="px-4 py-12 text-center text-[#8A8A9A] text-sm">
                    No leads found matching your filters.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
          {loading && (
            <div className="px-4 py-8 text-center text-sm text-[#8A8A9A]">Loading…</div>
          )}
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
      </div>
    </motion.div>
  )
}
