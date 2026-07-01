'use client'

import { useState, useMemo } from 'react'
import { motion } from 'framer-motion'

export interface CrawlResult {
  id: string
  domain?: string | null
  company_name?: string | null
  contact_name?: string | null
  role?: string | null
  email?: string | null
  phone?: string | null
  linkedin_url?: string | null
  source_page?: string | null
  status?: string | null
  pages_scanned?: number | null
}

interface CrawlResultsGridProps {
  results: CrawlResult[]
}

const STATUS_STYLES: Record<string, { bg: string; color: string; label: string }> = {
  enriched: { bg: 'rgba(0,210,160,0.15)', color: '#00D2A0', label: 'Enriched' },
  partial: { bg: 'rgba(255,193,7,0.12)', color: '#ffc107', label: 'Partial' },
  no_contact: { bg: 'rgba(255,255,255,0.06)', color: '#8A8A9A', label: 'No contact' },
}

const PAGE_SIZE = 25

function pathFromUrl(url: string): string {
  try {
    return new URL(url).pathname || '/'
  } catch {
    return url
  }
}

export default function CrawlResultsGrid({ results }: CrawlResultsGridProps) {
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)

  const filtered = useMemo(() => {
    const q = search.toLowerCase()
    return results.filter(
      (r) =>
        !q ||
        [r.domain, r.company_name, r.email, r.phone, r.contact_name, r.role, r.status]
          .some((v) => v?.toLowerCase().includes(q))
    )
  }, [results, search])

  const totalPages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE))
  const paged = filtered.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE)

  return (
    <div
      className="rounded-2xl overflow-hidden"
      style={{
        background: 'rgba(255,255,255,0.04)',
        border: '1px solid rgba(255,255,255,0.08)',
      }}
    >
      <div className="p-4 border-b border-white/8">
        <input
          type="text"
          placeholder="Filter by domain, email, name..."
          value={search}
          onChange={(e) => {
            setSearch(e.target.value)
            setPage(1)
          }}
          className="w-full bg-white/5 border border-white/10 rounded-lg px-4 py-2 text-sm text-[#F0F0F5] placeholder-[#8A8A9A] focus:outline-none focus:border-[#6C63FF]"
        />
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr style={{ color: '#8A8A9A', borderBottom: '1px solid rgba(255,255,255,0.06)' }}>
              {['Domain', 'Company', 'Email', 'Phone', 'LinkedIn', 'Source Page', 'Status'].map((h) => (
                <th key={h} className="text-left px-4 py-3 font-medium text-xs uppercase tracking-wide">
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {paged.map((r, i) => {
              const statusKey = r.status ?? 'no_contact'
              const badge = STATUS_STYLES[statusKey] ?? STATUS_STYLES.no_contact
              return (
                <motion.tr
                  key={r.id}
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  transition={{ delay: i * 0.02 }}
                  style={{ borderBottom: '1px solid rgba(255,255,255,0.04)' }}
                  className="hover:bg-white/[0.02]"
                >
                  <td className="px-4 py-3 text-[#F0F0F5]">
                    {r.domain ? (
                      <a
                        href={`https://${r.domain}`}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="hover:text-[#6C63FF] transition-colors"
                      >
                        {r.domain}
                      </a>
                    ) : (
                      '—'
                    )}
                  </td>
                  <td className="px-4 py-3 text-[#F0F0F5]">{r.company_name || '—'}</td>
                  <td className="px-4 py-3">
                    {r.email ? (
                      <a href={`mailto:${r.email}`} className="text-[#00D2A0] hover:underline">
                        {r.email}
                      </a>
                    ) : (
                      <span className="text-[#8A8A9A]">—</span>
                    )}
                  </td>
                  <td className="px-4 py-3 text-[#F0F0F5]">{r.phone || '—'}</td>
                  <td className="px-4 py-3">
                    {r.linkedin_url ? (
                      <a
                        href={r.linkedin_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="text-[#6C63FF] hover:underline truncate block max-w-[140px]"
                      >
                        Profile
                      </a>
                    ) : (
                      <span className="text-[#8A8A9A]">—</span>
                    )}
                  </td>
                  <td className="px-4 py-3">
                    {r.source_page ? (
                      <a
                        href={r.source_page}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="text-[#8A8A9A] hover:text-[#6C63FF] truncate block max-w-[160px]"
                      >
                        {pathFromUrl(r.source_page)}
                      </a>
                    ) : (
                      '—'
                    )}
                  </td>
                  <td className="px-4 py-3">
                    <span
                      className="text-xs px-2 py-1 rounded-full font-medium"
                      style={{ background: badge.bg, color: badge.color }}
                    >
                      {badge.label}
                    </span>
                  </td>
                </motion.tr>
              )
            })}
            {paged.length === 0 && (
              <tr>
                <td colSpan={7} className="px-4 py-8 text-center text-[#8A8A9A]">
                  No results match your filter.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      {totalPages > 1 && (
        <div className="flex items-center justify-between px-4 py-3 border-t border-white/8">
          <span className="text-xs text-[#8A8A9A]">
            Page {page} of {totalPages} · {filtered.length} results
          </span>
          <div className="flex gap-2">
            <button
              type="button"
              disabled={page <= 1}
              onClick={() => setPage((p) => p - 1)}
              className="px-3 py-1 rounded text-xs disabled:opacity-40"
              style={{ background: 'rgba(255,255,255,0.06)', color: '#F0F0F5' }}
            >
              Prev
            </button>
            <button
              type="button"
              disabled={page >= totalPages}
              onClick={() => setPage((p) => p + 1)}
              className="px-3 py-1 rounded text-xs disabled:opacity-40"
              style={{ background: 'rgba(255,255,255,0.06)', color: '#F0F0F5' }}
            >
              Next
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
