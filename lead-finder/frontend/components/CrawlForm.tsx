'use client'

import { useEffect, useState } from 'react'
import { motion } from 'framer-motion'
import { fetchPastSearches, parseExcelUrls, SearchSummary } from '@/lib/api'
import StopButton from '@/components/StopButton'

export interface CrawlParams {
  input_mode: 'paste' | 'from_search' | 'excel'
  urls?: string[]
  source_search_id?: string
  lead_filter?: string
  max_pages_per_site: number
  max_depth: number
  timeout_sec: number
  priority_paths: string[]
  require_contact: boolean
}

interface CrawlFormProps {
  onCrawl: (params: CrawlParams) => void
  onStop?: () => void
  isCrawling: boolean
  canStop?: boolean
}

const PATH_OPTIONS = [
  { id: 'contact', label: 'Contact' },
  { id: 'about', label: 'About' },
  { id: 'team', label: 'Team' },
  { id: 'careers', label: 'Careers' },
  { id: 'privacy', label: 'Privacy' },
]

const SOURCE_LABELS: Record<string, string> = {
  google_maps: 'Google Maps',
  justdial: 'JustDial',
  sulekha: 'Sulekha',
  indiamart: 'IndiaMART',
}

function formatSearchLabel(s: SearchSummary) {
  const source = SOURCE_LABELS[s.source_id] ?? s.source_id
  const date = s.created_at ? new Date(s.created_at).toLocaleDateString() : ''
  return `${s.keyword} — ${s.location} — ${source} — ${s.total_results} leads${date ? ` — ${date}` : ''}`
}

export default function CrawlForm({ onCrawl, onStop, isCrawling, canStop }: CrawlFormProps) {
  const [inputMode, setInputMode] = useState<'paste' | 'from_search' | 'upload_excel'>('paste')
  const [urlsText, setUrlsText] = useState('')
  const [excelUrls, setExcelUrls] = useState<string[]>([])
  const [excelMeta, setExcelMeta] = useState<{ column: string; rows: number; filename: string } | null>(null)
  const [excelError, setExcelError] = useState<string | null>(null)
  const [parsingExcel, setParsingExcel] = useState(false)
  const [pastSearches, setPastSearches] = useState<SearchSummary[]>([])
  const [selectedSearchId, setSelectedSearchId] = useState('')
  const [leadFilter, setLeadFilter] = useState('website_only')
  const [maxPages, setMaxPages] = useState(10)
  const [maxDepth, setMaxDepth] = useState(2)
  const [timeout, setTimeoutSec] = useState(15)
  const [priorityPaths, setPriorityPaths] = useState<string[]>(['contact', 'about', 'team'])
  const [requireContact, setRequireContact] = useState(true)

  useEffect(() => {
    if (inputMode === 'from_search') {
      fetchPastSearches()
        .then((data) => {
          setPastSearches(data)
          if (data.length > 0) setSelectedSearchId(data[0].id)
        })
        .catch(() => setPastSearches([]))
    }
  }, [inputMode])

  const urlLines = urlsText
    .split('\n')
    .map((l) => l.trim())
    .filter(Boolean)
  const uniqueUrls = [...new Set(urlLines)]

  const togglePath = (id: string) => {
    setPriorityPaths((prev) =>
      prev.includes(id) ? prev.filter((p) => p !== id) : [...prev, id]
    )
  }

  const handleExcelFile = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return
    setExcelError(null)
    setExcelUrls([])
    setExcelMeta(null)
    setParsingExcel(true)
    try {
      const data = await parseExcelUrls(file)
      setExcelUrls(data.urls)
      setExcelMeta({
        column: data.column_used,
        rows: data.total_rows,
        filename: file.name,
      })
    } catch (err: any) {
      setExcelError(err.message ?? 'Failed to parse file')
    } finally {
      setParsingExcel(false)
      e.target.value = ''
    }
  }

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (inputMode === 'paste' && uniqueUrls.length === 0) return
    if (inputMode === 'from_search' && !selectedSearchId) return
    if (inputMode === 'upload_excel' && excelUrls.length === 0) return

    onCrawl({
      input_mode: inputMode === 'upload_excel' ? 'excel' : inputMode,
      urls: inputMode === 'paste' ? uniqueUrls : inputMode === 'upload_excel' ? excelUrls : undefined,
      source_search_id: inputMode === 'from_search' ? selectedSearchId : undefined,
      lead_filter: leadFilter,
      max_pages_per_site: maxPages,
      max_depth: maxDepth,
      timeout_sec: timeout,
      priority_paths: priorityPaths.length > 0 ? priorityPaths : ['contact', 'about', 'team'],
      require_contact: requireContact,
    })
  }

  const inputClass =
    'bg-white/5 border border-white/10 rounded-lg px-4 py-3 text-[#F0F0F5] placeholder-[#8A8A9A] focus:outline-none focus:border-[#6C63FF] transition-colors w-full'
  const selectClass =
    'bg-[#0A0A0F] border border-white/10 rounded-lg px-4 py-3 text-[#F0F0F5] focus:outline-none focus:border-[#6C63FF] transition-colors cursor-pointer w-full'

  const canSubmit =
    !isCrawling &&
    !parsingExcel &&
    (inputMode === 'paste'
      ? uniqueUrls.length > 0
      : inputMode === 'upload_excel'
        ? excelUrls.length > 0
        : !!selectedSearchId)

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
        <h2 className="text-lg font-semibold text-[#F0F0F5] mb-4">Website Crawler</h2>

        {/* Input mode toggle */}
        <div className="mb-4">
          <label className="text-xs text-[#8A8A9A] uppercase tracking-wide mb-2 block">
            How do you want to start?
          </label>
          <div className="flex flex-wrap gap-2">
            {[
              { id: 'paste' as const, label: 'Paste URLs / domains' },
              { id: 'upload_excel' as const, label: 'Upload Excel' },
              { id: 'from_search' as const, label: 'From directory search' },
            ].map((opt) => (
              <button
                key={opt.id}
                type="button"
                disabled={isCrawling}
                onClick={() => setInputMode(opt.id)}
                className="px-4 py-2 rounded-lg text-sm font-medium transition-all disabled:opacity-50"
                style={{
                  background: inputMode === opt.id ? 'rgba(108,99,255,0.2)' : 'rgba(255,255,255,0.04)',
                  border: `1px solid ${inputMode === opt.id ? '#6C63FF' : 'rgba(255,255,255,0.1)'}`,
                  color: inputMode === opt.id ? '#F0F0F5' : '#8A8A9A',
                }}
              >
                {opt.label}
              </button>
            ))}
          </div>
        </div>

        {inputMode === 'paste' ? (
          <div className="flex flex-col gap-1 mb-4">
            <label className="text-xs text-[#8A8A9A] uppercase tracking-wide">
              Domains or URLs
            </label>
            <textarea
              rows={5}
              placeholder={'barista.co.in\nhttps://example.com\nacme.in'}
              value={urlsText}
              onChange={(e) => setUrlsText(e.target.value)}
              className={inputClass}
              disabled={isCrawling}
            />
            <span className="text-xs text-[#8A8A9A]">
              {uniqueUrls.length} site{uniqueUrls.length !== 1 ? 's' : ''} entered
              {urlLines.length > uniqueUrls.length ? ' · duplicates removed' : ''}
            </span>
          </div>
        ) : inputMode === 'upload_excel' ? (
          <div className="flex flex-col gap-3 mb-4">
            <label className="text-xs text-[#8A8A9A] uppercase tracking-wide">
              Upload spreadsheet
            </label>
            <div
              className="rounded-xl p-6 text-center border border-dashed transition-colors"
              style={{
                borderColor: excelUrls.length > 0 ? 'rgba(0,210,160,0.4)' : 'rgba(255,255,255,0.15)',
                background: 'rgba(255,255,255,0.02)',
              }}
            >
              <input
                type="file"
                accept=".xlsx,.xls,.csv"
                onChange={handleExcelFile}
                disabled={isCrawling || parsingExcel}
                className="hidden"
                id="excel-upload"
              />
              <label
                htmlFor="excel-upload"
                className={`cursor-pointer flex flex-col items-center gap-2 ${isCrawling || parsingExcel ? 'opacity-50 pointer-events-none' : ''}`}
              >
                <span className="text-3xl">📊</span>
                <span className="text-sm font-medium text-[#F0F0F5]">
                  {parsingExcel ? 'Reading file...' : 'Click to upload Excel or CSV'}
                </span>
                <span className="text-xs text-[#8A8A9A]">
                  .xlsx, .xls, or .csv — must have a Website, URL, or Domain column
                </span>
              </label>
            </div>

            {excelError && (
              <p className="text-sm" style={{ color: '#ff6b6b' }}>{excelError}</p>
            )}

            {excelMeta && excelUrls.length > 0 && (
              <div className="flex flex-col gap-2">
                <p className="text-sm text-[#00D2A0]">
                  ✓ {excelUrls.length} website{excelUrls.length !== 1 ? 's' : ''} found from column &quot;{excelMeta.column}&quot;
                  {' '}({excelMeta.rows} rows in {excelMeta.filename})
                </p>
                <div className="flex flex-wrap gap-2">
                  {excelUrls.slice(0, 8).map((url) => (
                    <span
                      key={url}
                      className="text-xs px-2 py-1 rounded-full"
                      style={{ background: 'rgba(108,99,255,0.15)', color: '#F0F0F5' }}
                    >
                      {url.replace(/^https?:\/\//, '')}
                    </span>
                  ))}
                  {excelUrls.length > 8 && (
                    <span className="text-xs text-[#8A8A9A] self-center">
                      +{excelUrls.length - 8} more
                    </span>
                  )}
                </div>
              </div>
            )}
          </div>
        ) : (
          <div className="flex flex-col gap-4 mb-4">
            <div className="flex flex-col gap-1">
              <label className="text-xs text-[#8A8A9A] uppercase tracking-wide">Past search</label>
              <select
                value={selectedSearchId}
                onChange={(e) => setSelectedSearchId(e.target.value)}
                className={selectClass}
                disabled={isCrawling || pastSearches.length === 0}
              >
                {pastSearches.length === 0 ? (
                  <option value="">No completed searches yet</option>
                ) : (
                  pastSearches.map((s) => (
                    <option key={s.id} value={s.id}>
                      {formatSearchLabel(s)}
                    </option>
                  ))
                )}
              </select>
            </div>
            <div className="flex flex-col gap-1">
              <label className="text-xs text-[#8A8A9A] uppercase tracking-wide">
                Include leads that have
              </label>
              <select
                value={leadFilter}
                onChange={(e) => setLeadFilter(e.target.value)}
                className={selectClass}
                disabled={isCrawling}
              >
                <option value="website_only">Website only</option>
                <option value="website_and_phone">Website + phone</option>
                <option value="all">All leads</option>
              </select>
            </div>
          </div>
        )}

        {/* Crawl settings */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-4">
          <div className="flex flex-col gap-1">
            <label className="text-xs text-[#8A8A9A] uppercase tracking-wide">Max pages / site</label>
            <select value={maxPages} onChange={(e) => setMaxPages(Number(e.target.value))} className={selectClass} disabled={isCrawling}>
              {[5, 10, 15, 20].map((n) => (
                <option key={n} value={n}>{n}</option>
              ))}
            </select>
          </div>
          <div className="flex flex-col gap-1">
            <label className="text-xs text-[#8A8A9A] uppercase tracking-wide">Max depth</label>
            <select value={maxDepth} onChange={(e) => setMaxDepth(Number(e.target.value))} className={selectClass} disabled={isCrawling}>
              {[1, 2, 3].map((n) => (
                <option key={n} value={n}>{n}</option>
              ))}
            </select>
          </div>
          <div className="flex flex-col gap-1">
            <label className="text-xs text-[#8A8A9A] uppercase tracking-wide">Timeout / page</label>
            <select value={timeout} onChange={(e) => setTimeoutSec(Number(e.target.value))} className={selectClass} disabled={isCrawling}>
              {[10, 15, 20, 30].map((n) => (
                <option key={n} value={n}>{n} sec</option>
              ))}
            </select>
          </div>
        </div>

        <div className="mb-4">
          <label className="text-xs text-[#8A8A9A] uppercase tracking-wide mb-2 block">
            Pages to prioritize
          </label>
          <div className="flex flex-wrap gap-3">
            {PATH_OPTIONS.map((opt) => (
              <label key={opt.id} className="flex items-center gap-2 text-sm text-[#F0F0F5] cursor-pointer">
                <input
                  type="checkbox"
                  checked={priorityPaths.includes(opt.id)}
                  onChange={() => togglePath(opt.id)}
                  disabled={isCrawling}
                  className="accent-[#6C63FF]"
                />
                {opt.label}
              </label>
            ))}
          </div>
        </div>

        <label className="flex items-center gap-2 text-sm text-[#F0F0F5] mb-6 cursor-pointer">
          <input
            type="checkbox"
            checked={requireContact}
            onChange={(e) => setRequireContact(e.target.checked)}
            disabled={isCrawling}
            className="accent-[#6C63FF]"
          />
          Only save rows with email or phone
        </label>

        <div className="flex gap-3">
          <motion.button
            type="submit"
            disabled={!canSubmit}
            whileHover={{ scale: 1.02 }}
            whileTap={{ scale: 0.98 }}
            className="flex-1 py-3 px-8 rounded-lg font-semibold text-white transition-all disabled:opacity-50 disabled:cursor-not-allowed"
            style={{ background: 'linear-gradient(135deg, #6C63FF, #5A52E0)' }}
          >
            {isCrawling ? (
              <span className="flex items-center justify-center gap-2">
                <span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                Crawling...
              </span>
            ) : (
              'Start Crawl →'
            )}
          </motion.button>

          {isCrawling && onStop && (
            <StopButton onClick={onStop} disabled={!canStop} />
          )}
        </div>
      </div>
    </motion.form>
  )
}
