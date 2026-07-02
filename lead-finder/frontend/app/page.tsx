'use client'

import { useState } from 'react'
import AppHeader, { AppTab } from '@/components/AppHeader'
import DirectorySearch from '@/components/DirectorySearch'
import WebsiteCrawler from '@/components/WebsiteCrawler'
import DecisionMakers from '@/components/DecisionMakers'
import LeadDatabase from '@/components/LeadDatabase'

export default function Home() {
  const [activeTab, setActiveTab] = useState<AppTab>('directory')

  return (
    <main className="min-h-screen">
      <AppHeader activeTab={activeTab} onTabChange={setActiveTab} />

      <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8">
        {activeTab === 'directory' && <DirectorySearch />}
        {activeTab === 'crawler' && <WebsiteCrawler />}
        {activeTab === 'decision_makers' && <DecisionMakers />}
        {activeTab === 'database' && <LeadDatabase />}
      </div>
    </main>
  )
}
