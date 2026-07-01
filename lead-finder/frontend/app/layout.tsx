import type { Metadata } from 'next'
import ParticlesBackground from '@/components/ParticlesBackground'
import './globals.css'

export const metadata: Metadata = {
  title: 'Lead Finder',
  description: 'Extract business leads from Google Maps and more',
}

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body style={{ backgroundColor: '#0A0A0F', minHeight: '100vh' }}>
        <ParticlesBackground />

        <div style={{ position: 'relative', zIndex: 1, minHeight: '100vh' }}>{children}</div>
      </body>
    </html>
  )
}
