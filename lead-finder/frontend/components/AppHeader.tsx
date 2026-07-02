'use client'

import { motion } from 'framer-motion'

export type AppTab = 'directory' | 'crawler' | 'decision_makers' | 'database'

interface AppHeaderProps {
  activeTab: AppTab
  onTabChange: (tab: AppTab) => void
}

const TABS: { id: AppTab; label: string }[] = [
  { id: 'directory', label: 'Directory Search' },
  { id: 'crawler', label: 'Website Crawler' },
  { id: 'decision_makers', label: 'Decision Makers' },
  { id: 'database', label: 'All Leads' },
]

export default function AppHeader({ activeTab, onTabChange }: AppHeaderProps) {
  return (
    <div style={{ borderBottom: '1px solid rgba(255,255,255,0.06)' }}>
      <div className="w-full py-8 px-6 text-center">
        <motion.h1
          initial={{ opacity: 0, y: -10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5 }}
          className="text-4xl font-bold mb-2"
          style={{
            background: 'linear-gradient(135deg, #6C63FF, #00D2A0)',
            WebkitBackgroundClip: 'text',
            WebkitTextFillColor: 'transparent',
          }}
        >
          Lead Finder
        </motion.h1>
        <motion.p
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ duration: 0.5, delay: 0.1 }}
          className="text-sm"
          style={{ color: '#8A8A9A' }}
        >
          Extract business leads from directories &amp; websites
        </motion.p>
      </div>

      <nav className="flex justify-center gap-1 px-4 pb-0">
        {TABS.map((tab) => {
          const active = activeTab === tab.id
          return (
            <button
              key={tab.id}
              type="button"
              onClick={() => onTabChange(tab.id)}
              className="relative px-6 py-3 text-sm font-medium transition-colors"
              style={{ color: active ? '#F0F0F5' : '#8A8A9A' }}
            >
              {tab.label}
              {active && (
                <motion.div
                  layoutId="tab-underline"
                  className="absolute bottom-0 left-0 right-0 h-0.5"
                  style={{ background: '#6C63FF' }}
                />
              )}
            </button>
          )
        })}
      </nav>
    </div>
  )
}
