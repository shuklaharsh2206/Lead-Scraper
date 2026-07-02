'use client'

import { useState, useEffect, useCallback, useRef } from 'react'
import dynamic from 'next/dynamic'
import { motion, AnimatePresence } from 'framer-motion'
import SearchForm from '@/components/SearchForm'
import LiveProgress from '@/components/LiveProgress'
import StatsCards from '@/components/StatsCards'
import LeadsGrid, { Lead } from '@/components/LeadsGrid'
import ExportButton from '@/components/ExportButton'
import { useSSE } from '@/lib/useSSE'
import { startSearch, fetchResults, stopSearch } from '@/lib/api'

const ParticleCard = dynamic(() => import('@/components/ui/ParticleCard'), { ssr: false })
const GlobalSpotlight = dynamic(
  () => import('@/components/ui/GlobalSpotlight').then((mod) => ({ default: mod.GlobalSpotlight })),
  { ssr: false }
)

export default function DirectorySearch() {
  const [searchId, setSearchId] = useState<string | null>(null)
  const [leads, setLeads] = useState<Lead[]>([])
  const [isSearching, setIsSearching] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const [isStopping, setIsStopping] = useState(false)

  const handleNewLead = useCallback((lead: any) => {
    setLeads((prev) => [...prev, lead as Lead])
  }, [])

  const { progress, state, displayFound } = useSSE(searchId, { onLead: handleNewLead })

  useEffect(() => {
    if (state === 'completed' && searchId) {
      fetchResults(searchId)
        .then((data) => {
          setLeads(data.leads ?? [])
          setIsSearching(false)
          setIsStopping(false)
        })
        .catch(() => {
          setError('Failed to load results.')
          setIsSearching(false)
          setIsStopping(false)
        })
    }
    if (state === 'error') {
      setError('Search stream error. Please try again.')
      setIsSearching(false)
    }
  }, [state, searchId])

  useEffect(() => {
    const status = progress.status.toLowerCase()
    if (status.includes('stopped') || status.includes('stopping')) {
      if (status.includes('stopped')) {
        setIsSearching(false)
        setIsStopping(false)
      }
    }
  }, [progress.status])

  const handleSearch = async (params: {
    source_id: string
    keyword: string
    location: string
    radius?: string
    total: number
    lat?: number
    lng?: number
  }) => {
    setError(null)
    setLeads([])
    setSearchId(null)
    setIsSearching(true)
    setIsStopping(false)

    try {
      const data = await startSearch(params)
      setSearchId(data.search_id)
    } catch (e: any) {
      setError(e.message ?? 'Failed to start search.')
      setIsSearching(false)
    }
  }

  const handleStop = async () => {
    if (!searchId || isStopping) return
    setIsStopping(true)
    try {
      await stopSearch(searchId)
    } catch (e: any) {
      setError(e.message ?? 'Failed to stop search.')
      setIsStopping(false)
    }
  }

  const isStopped = progress.status.toLowerCase().includes('stopped')

  const showResults = leads.length > 0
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
        <SearchForm
          onSearch={handleSearch}
          onStop={handleStop}
          isSearching={isSearching}
          canStop={!!searchId && !isStopping}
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
          <LiveProgress
            state={state}
            progress={progress}
            displayFound={displayFound}
            leads={leads}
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
            transition={{ duration: 0.4 }}
            className="flex flex-col gap-4"
          >
            <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
              <h2 className="text-lg font-semibold" style={{ color: '#F0F0F5' }}>
                Results
              </h2>
              {searchId && <ExportButton searchId={searchId} />}
            </div>
            <ParticleCard
              className="rounded-2xl"
              enableBorderGlow={true}
              clickEffect={true}
              glowColor="0, 210, 160"
              particleCount={4}
            >
              <StatsCards leads={leads} />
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
            transition={{ duration: 0.4, delay: 0.1 }}
          >
            <ParticleCard
              className="rounded-2xl"
              enableBorderGlow={true}
              clickEffect={false}
              glowColor="108, 99, 255"
              particleCount={6}
            >
              <LeadsGrid leads={leads} />
            </ParticleCard>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}
