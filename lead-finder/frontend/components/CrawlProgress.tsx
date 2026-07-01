'use client'

import { motion, AnimatePresence } from 'framer-motion'
import { SSEState, ProgressEvent } from '@/lib/useSSE'
import ProgressBar from './ProgressBar'

interface CrawlProgressProps {
  state: SSEState
  progress: ProgressEvent
  displayFound: number
  isStopped?: boolean
}

export default function CrawlProgress({ state, progress, displayFound, isStopped }: CrawlProgressProps) {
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
          <div className="flex flex-col gap-6">
            <div>
              <h3 className="text-lg font-semibold text-[#F0F0F5] mb-1">
                {isStopped ? 'Crawl Stopped' : isCompleted ? 'Crawl Complete' : 'Crawling websites...'}
              </h3>
              <p className="text-sm text-[#8A8A9A]">
                {isStopped
                  ? `Stopped — kept ${displayFound} contact${displayFound !== 1 ? 's' : ''}`
                  : isCompleted
                    ? `Found ${displayFound} contact${displayFound !== 1 ? 's' : ''}`
                    : 'Scanning contact, about, and team pages'}
              </p>
            </div>

            <ProgressBar percent={progress.percent} status={progress.status} />

            <div className="grid grid-cols-3 gap-2">
              {[
                { label: 'Initializing', threshold: 5 },
                { label: 'Crawling', threshold: 50 },
                { label: 'Extracting', threshold: 90 },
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

            {isActive && (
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
                <span className="text-sm text-[#8A8A9A]">contacts found</span>
              </div>
            )}
          </div>
        </motion.div>
      )}
    </AnimatePresence>
  )
}
