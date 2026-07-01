'use client'

export interface PipelineLead {
  id: string
  full_name?: string | null
  designation?: string | null
  company?: string | null
  location?: string | null
  linkedin_url?: string | null
  phone?: string | null
  email?: string | null
  website?: string | null
  quality_score?: number | null
  source_tags?: string | string[] | null
}

interface PipelineResultsGridProps {
  leads: PipelineLead[]
}

export default function PipelineResultsGrid({ leads }: PipelineResultsGridProps) {
  if (!leads.length) return null

  const formatTags = (tags: string | string[] | null | undefined) => {
    if (!tags) return '—'
    if (Array.isArray(tags)) return tags.join(', ')
    return tags
  }

  return (
    <div
      className="rounded-2xl overflow-hidden"
      style={{ border: '1px solid rgba(255,255,255,0.08)' }}
    >
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr style={{ background: 'rgba(255,255,255,0.04)' }}>
              {['Name', 'Designation', 'Company', 'Location', 'Mobile', 'Email', 'Website', 'Score', 'Sources', 'LinkedIn'].map(
                (h) => (
                  <th
                    key={h}
                    className="text-left px-4 py-3 text-xs font-semibold uppercase tracking-wide text-[#8A8A9A] whitespace-nowrap"
                  >
                    {h}
                  </th>
                )
              )}
            </tr>
          </thead>
          <tbody>
            {leads.map((lead) => (
              <tr
                key={lead.id}
                className="border-t border-white/5 hover:bg-white/[0.02]"
              >
                <td className="px-4 py-3 text-[#F0F0F5] font-medium whitespace-nowrap">
                  {lead.full_name || '—'}
                </td>
                <td className="px-4 py-3 text-[#C8C8D4] whitespace-nowrap">{lead.designation || '—'}</td>
                <td className="px-4 py-3 text-[#C8C8D4]">{lead.company || '—'}</td>
                <td className="px-4 py-3 text-[#8A8A9A]">{lead.location || '—'}</td>
                <td className="px-4 py-3 text-[#00D2A0] whitespace-nowrap">{lead.phone || '—'}</td>
                <td className="px-4 py-3 text-[#6C63FF]">{lead.email || '—'}</td>
                <td className="px-4 py-3">
                  {lead.website ? (
                    <a
                      href={lead.website.startsWith('http') ? lead.website : `https://${lead.website}`}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-[#00D2A0] hover:underline"
                    >
                      Link
                    </a>
                  ) : (
                    '—'
                  )}
                </td>
                <td className="px-4 py-3">
                  {lead.quality_score != null ? (
                    <span style={{ color: lead.quality_score >= 70 ? '#00D2A0' : '#F0F0F5' }}>
                      {lead.quality_score}
                    </span>
                  ) : (
                    '—'
                  )}
                </td>
                <td className="px-4 py-3 text-[#8A8A9A] text-xs">{formatTags(lead.source_tags)}</td>
                <td className="px-4 py-3">
                  {lead.linkedin_url ? (
                    <a
                      href={lead.linkedin_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-[#6C63FF] hover:underline"
                    >
                      View
                    </a>
                  ) : (
                    '—'
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
