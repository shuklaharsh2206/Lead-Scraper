'use client'

import { useEffect } from 'react'
import { MapContainer, TileLayer, CircleMarker, Popup, useMap } from 'react-leaflet'
import 'leaflet/dist/leaflet.css'

export interface MapLead {
  latitude?: number | null
  longitude?: number | null
  name?: string | null
  phone_number?: string | null
  website?: string | null
  address?: string | null
}

interface LeadMapProps {
  leads: MapLead[]
  isSearching: boolean
  displayFound: number
}

function FitBounds({ leads }: { leads: MapLead[] }) {
  const map = useMap()

  useEffect(() => {
    const valid = leads.filter(l => l.latitude && l.longitude)
    if (valid.length === 0) return

    if (valid.length === 1) {
      map.setView([valid[0].latitude!, valid[0].longitude!], 15)
      return
    }

    const lats = valid.map(l => l.latitude!)
    const lngs = valid.map(l => l.longitude!)
    const bounds: [[number, number], [number, number]] = [
      [Math.min(...lats), Math.min(...lngs)],
      [Math.max(...lats), Math.max(...lngs)],
    ]
    map.fitBounds(bounds, { padding: [40, 40] })
  }, [leads, map])

  return null
}

export default function LeadMap({ leads, isSearching, displayFound }: LeadMapProps) {
  const validLeads = leads.filter(l => l.latitude && l.longitude)
  const phoneCount = leads.filter(l => l.phone_number && l.phone_number.trim() !== '').length
  const noPhoneCount = leads.length - phoneCount

  const defaultCenter: [number, number] =
    validLeads.length > 0
      ? [validLeads[0].latitude!, validLeads[0].longitude!]
      : [28.6139, 77.209]

  return (
    <div className="relative w-full rounded-xl overflow-hidden" style={{ height: '380px' }}>

      {/* Plotted badge */}
      {validLeads.length > 0 && (
        <div
          className="absolute top-3 right-3 z-[1000] text-xs font-bold px-2 py-1 rounded-lg"
          style={{ background: 'rgba(0,210,160,0.18)', color: '#00D2A0', border: '1px solid rgba(0,210,160,0.3)' }}
        >
          {validLeads.length} plotted
        </div>
      )}

      {/* Searching overlay */}
      {isSearching && (
        <div className="absolute inset-0 z-[999] flex items-center justify-center rounded-xl"
             style={{ background: 'rgba(0,0,0,0.55)' }}>
          <div className="text-white text-sm font-medium" style={{ animation: 'pulse 2s infinite' }}>
            Searching... {displayFound} found
          </div>
        </div>
      )}

      {/* Leaflet Map */}
      <MapContainer
        center={defaultCenter}
        zoom={13}
        style={{ width: '100%', height: '380px' }}
        zoomControl={true}
      >
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />

        <FitBounds leads={validLeads} />

        {!isSearching && validLeads.map((lead, i) => {
          const hasPhone = !!(lead.phone_number && lead.phone_number.trim() !== '')
          return (
            <CircleMarker
              key={i}
              center={[lead.latitude!, lead.longitude!]}
              radius={8}
              fillColor={hasPhone ? '#00D2A0' : '#6C63FF'}
              color={hasPhone ? '#00D2A0' : '#6C63FF'}
              weight={2}
              opacity={1}
              fillOpacity={0.85}
            >
              <Popup>
                <div style={{ minWidth: '160px' }}>
                  <strong style={{ fontSize: '13px' }}>{lead.name}</strong>
                  {lead.phone_number && (
                    <div style={{ color: '#009e78', marginTop: '4px' }}>
                      {lead.phone_number}
                    </div>
                  )}
                  {lead.address && (
                    <div style={{ color: '#666', fontSize: '11px', marginTop: '4px' }}>
                      {lead.address}
                    </div>
                  )}
                </div>
              </Popup>
            </CircleMarker>
          )
        })}
      </MapContainer>

      {/* Legend */}
      {leads.length > 0 && (
        <div
          className="absolute bottom-3 left-3 z-[1000] flex flex-col gap-1 rounded-lg px-3 py-2 text-xs"
          style={{ background: 'rgba(0,0,0,0.7)' }}
        >
          <div className="flex items-center gap-2">
            <div className="w-2.5 h-2.5 rounded-full" style={{ background: '#00D2A0' }} />
            <span className="text-white">Phone ({phoneCount})</span>
          </div>
          <div className="flex items-center gap-2">
            <div className="w-2.5 h-2.5 rounded-full" style={{ background: '#6C63FF' }} />
            <span className="text-white">No phone ({noPhoneCount})</span>
          </div>
        </div>
      )}
    </div>
  )
}
