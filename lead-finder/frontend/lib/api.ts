const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

export function filenameFromResponse(res: Response, fallback: string): string {
  const disposition = res.headers.get('Content-Disposition') || ''
  const match = disposition.match(/filename="?([^"]+)"?/)
  return match ? match[1] : fallback
}

export async function fetchSources() {
  const res = await fetch(`${API_URL}/api/sources`)
  if (!res.ok) throw new Error('Failed to fetch sources')
  return res.json()
}

export async function startSearch(payload: {
  source_id: string
  keyword: string
  location: string
  radius?: string
  total: number
  lat?: number
  lng?: number
}) {
  const res = await fetch(`${API_URL}/api/search`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
  if (!res.ok) throw new Error('Failed to start search')
  return res.json()
}

export async function reverseGeocode(lat: number, lng: number): Promise<{
  pincode: string | null
  city: string | null
  display_name: string | null
}> {
  const res = await fetch(`${API_URL}/api/location/reverse`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ lat, lng }),
  })
  if (!res.ok) throw new Error('Failed to resolve location')
  return res.json()
}

export async function fetchResults(searchId: string) {
  const res = await fetch(`${API_URL}/api/results/${searchId}`)
  if (!res.ok) throw new Error('Failed to fetch results')
  return res.json()
}

export function getExportUrl(searchId: string, format: 'xlsx' | 'csv') {
  return `${API_URL}/api/export/${searchId}?format=${format}`
}

export function getProgressUrl(searchId: string) {
  return `${API_URL}/api/search/${searchId}/progress`
}

export async function stopSearch(searchId: string) {
  const res = await fetch(`${API_URL}/api/search/${searchId}/stop`, { method: 'POST' })
  if (!res.ok) {
    const err = await res.json().catch(() => ({}))
    throw new Error(err.detail || 'Failed to stop search')
  }
  return res.json()
}

// --- Website Crawler ---

export interface SearchSummary {
  id: string
  source_id: string
  keyword: string
  location: string
  status: string
  total_results: number
  created_at: string | null
}

export async function fetchPastSearches(): Promise<SearchSummary[]> {
  const res = await fetch(`${API_URL}/api/searches`)
  if (!res.ok) throw new Error('Failed to fetch past searches')
  return res.json()
}

export interface ExcelParseResult {
  urls: string[]
  count: number
  column_used: string
  total_rows: number
}

export async function parseExcelUrls(file: File): Promise<ExcelParseResult> {
  const form = new FormData()
  form.append('file', file)
  const res = await fetch(`${API_URL}/api/crawl/parse-excel`, {
    method: 'POST',
    body: form,
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({}))
    const detail = err.detail
    throw new Error(
      typeof detail === 'string' ? detail : Array.isArray(detail) ? detail[0]?.msg : 'Failed to parse file'
    )
  }
  return res.json()
}

export async function startCrawl(payload: {
  input_mode: 'paste' | 'from_search' | 'excel'
  urls?: string[]
  source_search_id?: string
  lead_filter?: string
  max_pages_per_site: number
  max_depth: number
  timeout_sec: number
  priority_paths: string[]
  require_contact: boolean
}) {
  const res = await fetch(`${API_URL}/api/crawl`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({}))
    throw new Error(err.detail || 'Failed to start crawl')
  }
  return res.json()
}

export async function fetchCrawlResults(crawlId: string) {
  const res = await fetch(`${API_URL}/api/crawl/${crawlId}/results`)
  if (!res.ok) throw new Error('Failed to fetch crawl results')
  return res.json()
}

export function getCrawlProgressUrl(crawlId: string) {
  return `${API_URL}/api/crawl/${crawlId}/progress`
}

export function getCrawlExportUrl(crawlId: string, format: 'xlsx' | 'csv') {
  return `${API_URL}/api/crawl-export/${crawlId}?format=${format}`
}

export async function stopCrawl(crawlId: string) {
  const res = await fetch(`${API_URL}/api/crawl/${crawlId}/stop`, { method: 'POST' })
  if (!res.ok) {
    const err = await res.json().catch(() => ({}))
    throw new Error(err.detail || 'Failed to stop crawl')
  }
  return res.json()
}

// --- Decision Makers Pipeline ---

export async function startPipeline(payload: {
  keyword: string
  location: string
  total: number
}) {
  const res = await fetch(`${API_URL}/api/pipeline`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({}))
    throw new Error(err.detail || 'Failed to start pipeline')
  }
  return res.json()
}

export async function fetchPipelineResults(jobId: string) {
  const res = await fetch(`${API_URL}/api/pipeline/${jobId}/results`)
  if (!res.ok) throw new Error('Failed to fetch pipeline results')
  return res.json()
}

export function getPipelineProgressUrl(jobId: string) {
  return `${API_URL}/api/pipeline/${jobId}/progress`
}

export function getPipelineExportUrl(jobId: string, format: 'xlsx' | 'csv') {
  return `${API_URL}/api/pipeline-export/${jobId}?format=${format}`
}

export async function stopPipeline(jobId: string) {
  const res = await fetch(`${API_URL}/api/pipeline/${jobId}/stop`, { method: 'POST' })
  if (!res.ok) {
    const err = await res.json().catch(() => ({}))
    throw new Error(err.detail || 'Failed to stop pipeline')
  }
  return res.json()
}

// --- All Leads Database ---

export interface AllLead {
  id: string
  search_id: string
  source: string | null
  source_url: string | null
  name: string | null
  address: string | null
  phone_number: string | null
  website: string | null
  domain: string | null
  category: string | null
  location: string | null
  reviews_count: number | null
  reviews_average: number | null
  latitude: number | null
  longitude: number | null
  created_at: string | null
}

export interface AllLeadsFilters {
  source_id?: string
  keyword?: string
  location?: string
  has_phone?: boolean
  has_website?: boolean
  q?: string
  sort_by?: string
  sort_dir?: 'asc' | 'desc'
  page?: number
  page_size?: number
}

function buildLeadsParams(filters: AllLeadsFilters): URLSearchParams {
  const params = new URLSearchParams()
  Object.entries(filters).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== '' && value !== false) {
      params.set(key, String(value))
    }
  })
  return params
}

export async function fetchAllLeads(filters: AllLeadsFilters): Promise<{
  total: number
  page: number
  page_size: number
  leads: AllLead[]
}> {
  const res = await fetch(`${API_URL}/api/leads?${buildLeadsParams(filters)}`)
  if (!res.ok) throw new Error('Failed to fetch leads')
  return res.json()
}

export async function fetchLeadFilterOptions(): Promise<{
  sources: string[]
  categories: string[]
  locations: string[]
}> {
  const res = await fetch(`${API_URL}/api/leads/filters`)
  if (!res.ok) throw new Error('Failed to fetch filter options')
  return res.json()
}

export function getAllLeadsExportUrl(filters: AllLeadsFilters, format: 'xlsx' | 'csv'): string {
  const params = buildLeadsParams(filters)
  params.set('format', format)
  return `${API_URL}/api/leads/export?${params.toString()}`
}
