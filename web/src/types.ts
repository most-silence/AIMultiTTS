export interface Health {
  status: string
  version: string
  backends: string[]
  cache: {
    count: number
    hits: number
    misses: number
    size_limit_bytes: number
  }
}

export interface Voice {
  id: string
  display_name: string
  backend: string
  backend_voice_id: string
  language: string
  license: string
  enabled: boolean
  tags: Record<string, string>
}

export interface Character {
  id: string
  project_id: string
  canonical_name: string
  profile: Record<string, string>
  confidence: number
  evidence_count: number
  voice_id: string | null
  locked: boolean
  version: number
  locked_at: string | null
}

export interface SegmentItem {
  text: string
  kind: 'narration' | 'dialogue'
  speaker_hint: string | null
}
