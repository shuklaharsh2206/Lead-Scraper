'use client'

import { useState, useEffect, useCallback, useRef } from 'react'
import dynamic from 'next/dynamic'
import { motion, AnimatePresence } from 'framer-motion'
import PipelineForm, { PipelineParams } from '@/components/PipelineForm'
import PipelineProgress from '@/components/PipelineProgress'
import PipelineResultsGrid, { PipelineLead } from '@/components/PipelineResultsGrid'
import PipelineExportButton from '@/components/PipelineExportButton'
import { useSSE } from '@/lib/useSSE'
import { startPipeline, fetchPipelineResults, stopPipeline } from '@/lib/api'

const ParticleCard = dynamic(() => import('@/components/ui/ParticleCard'), { ssr: false })
const GlobalSpotlight = dynamic(
  () => import('@/components/ui/GlobalSpotlight').then((mod) => ({ default: mod.GlobalSpotlight })),
  { ssr: false }
)

export default function DecisionMakers() {
  const [jobId, setJobId] = useState<string | null>(null)
  const [leads, setLeads] = useState<PipelineLead[]>([])
  const [isRunning, setIsRunning] = useState(false)
  const [isStopping, setIsStopping] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const handleNewLead = useCallback((lead: any) => {
    setLeads((prev) => [...prev, lead as PipelineLead])
  }, [])

  const { progress, state, displayFound } = useSSE(jobId, {
    mode: 'pipeline',
    onLead: handleNewLead,
  })

  useEffect(() => {
    if (state === 'completed' && jobId) {
      fetchPipelineResults(jobId)
        .then((data) => {
          setLeads(data.leads ?? [])
          setIsRunning(false)
          setIsStopping(false)
        })
        .catch(() => {
          setError('Failed to load pipeline results.')
          setIsRunning(false)
          setIsStopping(false)
        })
    }
    if (state === 'error') {
      setError('Pipeline stream error. Please try again.')
      setIsRunning(false)
    }
  }, [state, jobId])

  useEffect(() => {
    const status = progress.status.toLowerCase()
    if (status.includes('stopped')) {
      setIsRunning(false)
      setIsStopping(false)
    }
  }, [progress.status])

  const handleStart = async (params: PipelineParams) => {
    setError(null)
    setLeads([])
    setJobId(null)
    setIsRunning(true)
    setIsStopping(false)
    try {
      const data = await startPipeline(params)
      setJobId(data.job_id)
    } catch (e: any) {
      setError(e.message ?? 'Failed to start pipeline.')
      setIsRunning(false)
    }
  }

  const handleStop = async () => {
    if (!jobId || isStopping) return
    setIsStopping(true)
    try {
      await stopPipeline(jobId)
    } catch (e: any) {
      setError(e.message ?? 'Failed to stop pipeline.')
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
        <PipelineForm
          onStart={handleStart}
          onStop={handleStop}
          isRunning={isRunning}
          canStop={!!jobId && !isStopping}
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
          <PipelineProgress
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
            className="flex flex-col gap-4"
          >
            <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
              <h2 className="text-lg font-semibold text-[#F0F0F5]">
                Decision Makers ({leads.length})
              </h2>
              {jobId && (state === 'completed' || isStopped) && (
                <PipelineExportButton jobId={jobId} />
              )}
            </div>
            <ParticleCard
              className="rounded-2xl"
              enableBorderGlow={true}
              clickEffect={false}
              glowColor="108, 99, 255"
              particleCount={6}
            >
              <PipelineResultsGrid leads={leads} />
            </ParticleCard>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}
