'use client'

import { useEffect, useState } from 'react'
import Particles from '@/components/ui/Particles'

export default function ParticlesBackground() {
  const [mounted, setMounted] = useState(false)
  const [pixelRatio, setPixelRatio] = useState(1)

  useEffect(() => {
    setPixelRatio(Math.min(window.devicePixelRatio || 1, 2))
    setMounted(true)
  }, [])

  if (!mounted) return null

  return (
    <div
      aria-hidden
      style={{
        position: 'fixed',
        top: 0,
        left: 0,
        width: '100vw',
        height: '100vh',
        zIndex: 0,
        pointerEvents: 'none',
      }}
    >
      <Particles
        particleCount={200}
        particleSpread={10}
        speed={0.2}
        particleColors={['#6C63FF', '#00D2A0', '#8A8A9A']}
        moveParticlesOnHover={true}
        alphaParticles={true}
        particleBaseSize={100}
        disableRotation={false}
        pixelRatio={pixelRatio}
      />
    </div>
  )
}
