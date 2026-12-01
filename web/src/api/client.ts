import type { Character, Health, SegmentItem, Voice } from '@/types'

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, {
    ...init,
    headers: {
      'Content-Type': 'application/json',
      ...(init?.headers ?? {}),
    },
  })
  if (!response.ok) {
    const detail = await response.text()
    throw new Error(`${response.status}: ${detail}`)
  }
  return response.json() as Promise<T>
}

function post<T>(path: string, body: unknown): Promise<T> {
  return request<T>(path, { method: 'POST', body: JSON.stringify(body) })
}

export const api = {
  health: () => request<Health>('/api/health'),
  voices: () => request<{ items: Voice[] }>('/api/voices'),
  syncVoices: () => request<{ synced: Record<string, number> }>('/api/voices/sync', { method: 'POST' }),
  characters: (projectId?: string) =>
    request<{ items: Character[] }>(
      projectId ? `/api/characters?project_id=${encodeURIComponent(projectId)}` : '/api/characters',
    ),
  createCharacter: (body: {
    project_id: string
    canonical_name: string
    alias?: string
    profile?: Record<string, string>
    evidence?: number
  }) => post<Character>('/api/characters', body),
  confirm: (id: string, voiceId: string) =>
    post<Character>(`/api/characters/${id}/confirm`, { voice_id: voiceId }),
  revoice: (id: string, voiceId: string, reason?: string) =>
    post<Character>(`/api/characters/${id}/revoice`, { voice_id: voiceId, reason }),
  segment: (text: string, maxChars = 160) =>
    post<{ items: SegmentItem[] }>('/api/segment', { text, max_chars: maxChars }),
  async preview(text: string, voice: string): Promise<Blob> {
    const response = await fetch('/v1/audio/speech', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ model: 'kitten-mini', voice, input: text, speed: 1 }),
    })
    if (!response.ok) {
      throw new Error(`${response.status}: ${await response.text()}`)
    }
    return response.blob()
  },
}
