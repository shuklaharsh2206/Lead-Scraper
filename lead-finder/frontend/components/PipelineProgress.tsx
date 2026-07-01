'use client'

import { motion, AnimatePresence } from 'framer-motion'
import { SSEState, ProgressEvent } from '@/lib/useSSE'
import ProgressBar from './ProgressBar'

interface PipelineProgressProps {
  state: SSEState
  progress: ProgressEvent
  displayFound: number
  isStopped?: boolean
}

const PHASES = [
  { label: 'Phase 1: LinkedIn Search', threshold: 15 },
  { label: 'Phase 2: Profile Scrape', threshold: 55 },
  { label: 'Phase 5: Contact Find', threshold: 90 },
]

export default function PipelineProgress({
  state,
  progress,
  displayFound,
  isStopped,
}: PipelineProgressProps) {
  const isActive = state === 'connecting' || state === 'streaming'
  const isCompleted = state === 'completed'

  return (
    <AnimatePresence>
      {(isActive || isCompleted) && (
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: -20 }}
          className="w-full rounded-2xl p-6"
          style={{
            background: 'rgba(255,255,255,0.04)',
            border: '1px solid rgba(255,255,255,0.08)',
          }}
        >
          <div className="flex flex-col gap-6">
            <div>
              <h3 className="text-lg font-semibold text-[#F0F0F5] mb-1">
                {isStopped ? 'Pipeline Stopped' : isCompleted ? 'Pipeline Complete' : 'Finding decision makers...'}
              </h3>
              <p className="text-sm text-[#8A8A9A]">{progress.status || 'Initializing...'}</p>
            </div>

            <ProgressBar percent={progress.percent} status={progress.status} />

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
              {PHASES.map(({ label, threshold }) => {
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

            {(isActive || isCompleted) && (
              <div className="flex items-center gap-3">
                <span className="text-3xl font-bold" style={{ color: '#00D2A0' }}>
                  {displayFound}
                </span>
                <span className="text-sm text-[#8A8A9A]">decision makers with contact</span>
              </div>
            )}
          </div>
        </motion.div>
      )}
    </AnimatePresence>
  )
}
