'use client'

import { motion } from 'framer-motion'
import { CrawlResult } from './CrawlResultsGrid'

interface CrawlStatsCardsProps {
  results: CrawlResult[]
  totalSites?: number
}

export default function CrawlStatsCards({ results, totalSites }: CrawlStatsCardsProps) {
  const withEmail = results.filter((r) => r.email).length
  const withPhone = results.filter((r) => r.phone).length
  const pagesScanned = results.reduce((sum, r) => sum + (r.pages_scanned ?? 0), 0)

  const cards = [
    { label: 'Sites Crawled', value: totalSites ?? results.length, color: '#6C63FF', icon: '🌐' },
    { label: 'Emails Found', value: withEmail, color: '#00D2A0', icon: '✉️' },
    { label: 'Phones Found', value: withPhone, color: '#00D2A0', icon: '📞' },
    { label: 'Pages Scanned', value: pagesScanned, color: '#6C63FF', icon: '📄' },
  ]

  return (
    <div className="grid grid-cols-2 md:grid-cols-4 gap-4 w-full">
      {cards.map((card, i) => (
        <motion.div
          key={card.label}
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.3, delay: i * 0.07 }}
          className="rounded-xl p-5 flex flex-col gap-2"
          style={{
            background: 'rgba(255,255,255,0.04)',
            border: '1px solid rgba(255,255,255,0.08)',
          }}
        >
          <div className="flex items-center justify-between">
            <span className="text-xs text-[#8A8A9A] uppercase tracking-wide">{card.label}</span>
            <span className="text-lg">{card.icon}</span>
          </div>
          <motion.div
            key={String(card.value)}
            initial={{ scale: 1.1 }}
            animate={{ scale: 1 }}
            className="text-3xl font-bold"
            style={{ color: card.color }}
          >
            {card.value}
          </motion.div>
        </motion.div>
      ))}
    </div>
  )
}
