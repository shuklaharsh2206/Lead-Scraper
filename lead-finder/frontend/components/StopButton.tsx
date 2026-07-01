'use client'

interface StopButtonProps {
  onClick: () => void
  disabled?: boolean
  label?: string
}

export default function StopButton({ onClick, disabled, label = 'Stop' }: StopButtonProps) {
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={disabled}
      className="px-6 py-3 rounded-lg font-semibold text-sm transition-all disabled:opacity-50 disabled:cursor-not-allowed whitespace-nowrap"
      style={{
        background: 'rgba(255,80,80,0.15)',
        color: '#ff6b6b',
        border: '1px solid rgba(255,80,80,0.35)',
      }}
    >
      {label}
    </button>
  )
}
