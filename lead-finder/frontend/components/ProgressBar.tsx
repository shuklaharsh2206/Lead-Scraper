'use client'

import { motion } from 'framer-motion'

interface ProgressBarProps {
  percent: number
  status: string
}

export default function ProgressBar({ percent, status }: ProgressBarProps) {
  return (
    <div className="w-full">
      <div className="flex justify-between items-center mb-2">
        <span className="text-sm text-[#8A8A9A]">{status}</span>
        <span className="text-sm font-semibold text-[#6C63FF]">{percent}%</span>
      </div>
      <div className="w-full h-2 rounded-full" style={{ background: 'rgba(255,255,255,0.08)' }}>
        <motion.div
          className="h-2 rounded-full"
          style={{ background: 'linear-gradient(90deg, #6C63FF, #00D2A0)' }}
          initial={{ width: '0%' }}
          animate={{ width: `${percent}%` }}
          transition={{ duration: 0.5, ease: 'easeOut' }}
        />
      </div>
    </div>
  )
}
