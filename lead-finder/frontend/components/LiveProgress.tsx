'use client'

import dynamic from 'next/dynamic'
import { motion, AnimatePresence } from 'framer-motion'
import { SSEState, ProgressEvent } from '@/lib/useSSE'
import ProgressBar from './ProgressBar'

const LeadMap = dynamic(() => import('./ui/LeadMap'), {
  ssr: false,
  loading: () => (
    <div
      className="w-full rounded-xl flex items-center justify-center"
      style={{ height: '380px', background: 'rgba(255,255,255,0.04)', border: '1px solid rgba(255,255,255,0.08)' }}
    >
      <span style={{ color: '#8A8A9A', fontSize: '14px' }}>Loading map...</span>
    </div>
  ),
})

interface Lead {
  latitude?: number | null
  longitude?: number | null
  name?: string | null
  phone_number?: string | null
  website?: string | null
  address?: string | null
}

interface LiveProgressProps {
  state: SSEState
  progress: ProgressEvent
  displayFound: number
  leads?: Lead[]
  isStopped?: boolean
}

export default function LiveProgress({ state, progress, displayFound, leads = [], isStopped }: LiveProgressProps) {
  const isActive = state === 'connecting' || state === 'streaming'
  const isCompleted = state === 'completed'

  return (
    <AnimatePresence>
      {(isActive || isCompleted) && (
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: -20 }}
          transition={{ duration: 0.4 }}
          className="w-full rounded-2xl p-6"
          style={{
            background: 'rgba(255,255,255,0.04)',
            border: '1px solid rgba(255,255,255,0.08)',
          }}
        >
          <div className="flex flex-col md:flex-row gap-4 w-full">

            {/* Map — left side */}
            <div className="w-full md:w-[45%]" style={{ minHeight: '380px' }}>
              <LeadMap
                leads={leads}
                isSearching={isActive}
                displayFound={displayFound}
              />
            </div>

            {/* Progress panel — right side */}
            <div className="w-full md:w-[55%] flex flex-col justify-center gap-6 px-4">
              <div>
                <h3 className="text-lg font-semibold text-[#F0F0F5] mb-1">
                  {isStopped ? 'Search Stopped' : isCompleted ? 'Search Complete' : 'Scanning...'}
                </h3>
                <p className="text-sm text-[#8A8A9A]">
                  {isStopped
                    ? `Stopped — kept ${displayFound} business${displayFound !== 1 ? 'es' : ''}`
                    : isCompleted
                      ? `Found ${displayFound} businesses`
                      : 'Extracting business data in real time'}
                </p>
              </div>

              <ProgressBar percent={progress.percent} status={progress.status} />

              <div className="grid grid-cols-3 gap-2">
                {[
                  { label: 'Initializing', threshold: 10 },
                  { label: 'Scanning', threshold: 45 },
                  { label: 'Processing', threshold: 90 },
                ].map(({ label, threshold }) => {
                  const done = progress.percent >= threshold
                  return (
                    <div
                      key={label}
                      className="flex items-center gap-2 text-xs"
                      style={{ color: done ? '#00D2A0' : '#8A8A9A' }}
                    >
                      <div
                        className="w-2 h-2 rounded-full flex-shrink-0"
                        style={{ background: done ? '#00D2A0' : 'rgba(255,255,255,0.15)' }}
                      />
                      {label}
                    </div>
                  )
                })}
              </div>

              {/* Live found counter when no coords yet */}
              {isActive && leads.filter(l => l.latitude).length === 0 && (
                <div className="flex items-center gap-3">
                  <motion.span
                    key={displayFound}
                    className="text-3xl font-bold"
                    style={{ color: '#00D2A0' }}
                    initial={{ scale: 1.2 }}
                    animate={{ scale: 1 }}
                    transition={{ duration: 0.15 }}
                  >
                    {displayFound}
                  </motion.span>
                  <span className="text-sm text-[#8A8A9A]">businesses found</span>
                </div>
              )}
            </div>
          </div>
        </motion.div>
      )}
    </AnimatePresence>
  )
}
