'use client'

import { useState, useEffect, useCallback, useRef } from 'react'
import dynamic from 'next/dynamic'
import { motion, AnimatePresence } from 'framer-motion'
import CrawlForm, { CrawlParams } from '@/components/CrawlForm'
import CrawlProgress from '@/components/CrawlProgress'
import CrawlStatsCards from '@/components/CrawlStatsCards'
import CrawlResultsGrid, { CrawlResult } from '@/components/CrawlResultsGrid'
import CrawlExportButton from '@/components/CrawlExportButton'
import { useSSE } from '@/lib/useSSE'
import { startCrawl, fetchCrawlResults, stopCrawl } from '@/lib/api'

const ParticleCard = dynamic(() => import('@/components/ui/ParticleCard'), { ssr: false })
const GlobalSpotlight = dynamic(
  () => import('@/components/ui/GlobalSpotlight').then((mod) => ({ default: mod.GlobalSpotlight })),
  { ssr: false }
)

export default function WebsiteCrawler() {
  const [crawlId, setCrawlId] = useState<string | null>(null)
  const [results, setResults] = useState<CrawlResult[]>([])
  const [isCrawling, setIsCrawling] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [isStopping, setIsStopping] = useState(false)

  const [totalSites, setTotalSites] = useState(0)

  const handleNewResult = useCallback((row: any) => {
    setResults((prev) => [...prev, row as CrawlResult])
  }, [])

  const { progress, state, displayFound } = useSSE(crawlId, {
    mode: 'crawl',
    onLead: handleNewResult,
  })

  useEffect(() => {
    if (state === 'completed' && crawlId) {
      fetchCrawlResults(crawlId)
        .then((data) => {
          setResults(data.results ?? [])
          setIsCrawling(false)
          setIsStopping(false)
        })
        .catch(() => {
          setError('Failed to load crawl results.')
          setIsCrawling(false)
          setIsStopping(false)
        })
    }
    if (state === 'error') {
      setError('Crawl stream error. Please try again.')
      setIsCrawling(false)
    }
  }, [state, crawlId])

  useEffect(() => {
    const status = progress.status.toLowerCase()
    if (status.includes('stopped')) {
      setIsCrawling(false)
      setIsStopping(false)
    }
  }, [progress.status])

  const handleCrawl = async (params: CrawlParams) => {
    setError(null)
    setResults([])
    setCrawlId(null)
    setIsCrawling(true)
    setIsStopping(false)
    setTotalSites(params.urls?.length ?? 0)

    try {
      const data = await startCrawl(params)
      setCrawlId(data.crawl_id)
      if (data.total_sites) setTotalSites(data.total_sites)
    } catch (e: any) {
      setError(e.message ?? 'Failed to start crawl.')
      setIsCrawling(false)
    }
  }

  const handleStop = async () => {
    if (!crawlId || isStopping) return
    setIsStopping(true)
    try {
      await stopCrawl(crawlId)
    } catch (e: any) {
      setError(e.message ?? 'Failed to stop crawl.')
      setIsStopping(false)
    }
  }

  const isStopped = progress.status.toLowerCase().includes('stopped')
  const showResults = results.length > 0
  const showProgress = state === 'connecting' || state === 'streaming' || state === 'completed'
  const sectionsRef = useRef<HTMLDivElement>(null)

  return (
    <div ref={sectionsRef} className="flex flex-col gap-6 bento-section">
      <GlobalSpotlight gridRef={sectionsRef} glowColor="108, 99, 255" spotlightRadius={300} />

      <ParticleCard
        className="rounded-2xl"
        enableBorderGlow={true}
        clickEffect={false}
        glowColor="108, 99, 255"
        particleCount={6}
      >
        <CrawlForm
          onCrawl={handleCrawl}
          onStop={handleStop}
          isCrawling={isCrawling}
          canStop={!!crawlId && !isStopping}
        />
      </ParticleCard>

      <AnimatePresence>
        {error && (
          <motion.div
            initial={{ opacity: 0, y: -8 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0 }}
            className="rounded-xl px-5 py-4 text-sm"
            style={{
              background: 'rgba(255,80,80,0.1)',
              border: '1px solid rgba(255,80,80,0.25)',
              color: '#ff6b6b',
            }}
          >
            {error}
          </motion.div>
        )}
      </AnimatePresence>

      {showProgress && (
        <ParticleCard
          className="rounded-2xl"
          enableBorderGlow={true}
          clickEffect={false}
          glowColor="108, 99, 255"
          particleCount={8}
        >
          <CrawlProgress
            state={state}
            progress={progress}
            displayFound={displayFound}
            isStopped={isStopped}
          />
        </ParticleCard>
      )}

      <AnimatePresence>
        {showResults && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0 }}
            className="flex flex-col gap-4"
          >
            <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
              <h2 className="text-lg font-semibold" style={{ color: '#F0F0F5' }}>
                Crawl Results
              </h2>
              {crawlId && state === 'completed' && (
                <CrawlExportButton crawlId={crawlId} />
              )}
            </div>
            <ParticleCard
              className="rounded-2xl"
              enableBorderGlow={true}
              clickEffect={true}
              glowColor="0, 210, 160"
              particleCount={4}
            >
              <CrawlStatsCards results={results} totalSites={totalSites || results.length} />
            </ParticleCard>
          </motion.div>
        )}
      </AnimatePresence>

      <AnimatePresence>
        {showResults && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0 }}
            transition={{ delay: 0.1 }}
          >
            <ParticleCard
              className="rounded-2xl"
              enableBorderGlow={true}
              clickEffect={false}
              glowColor="108, 99, 255"
              particleCount={6}
            >
              <CrawlResultsGrid results={results} />
            </ParticleCard>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}
