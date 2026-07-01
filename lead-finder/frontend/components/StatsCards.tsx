'use client'

import { motion } from 'framer-motion'

interface Lead {
  phone_number?: string | null
  website?: string | null
  reviews_average?: number | null
}

interface StatsCardsProps {
  leads: Lead[]
}

export default function StatsCards({ leads }: StatsCardsProps) {
  const total = leads.length
  const withPhone = leads.filter((l) => l.phone_number).length
  const withWebsite = leads.filter((l) => l.website).length
  const ratings = leads.filter((l) => l.reviews_average).map((l) => l.reviews_average as number)
  const avgRating = ratings.length
    ? (ratings.reduce((a, b) => a + b, 0) / ratings.length).toFixed(1)
    : '—'

  const cards = [
    {
      label: 'Total Leads',
      value: total,
      icon: '🏢',
      color: '#6C63FF',
    },
    {
      label: 'With Phone',
      value: withPhone,
      icon: '📞',
      color: '#00D2A0',
    },
    {
      label: 'With Website',
      value: withWebsite,
      icon: '🌐',
      color: '#6C63FF',
    },
    {
      label: 'Avg Rating',
      value: avgRating,
      icon: '⭐',
      color: '#00D2A0',
    },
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
            transition={{ duration: 0.2 }}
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
