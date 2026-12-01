<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { api } from '@/api/client'
import type { Character, Voice } from '@/types'

const characters = ref<Character[]>([])
const voices = ref<Voice[]>([])
const error = ref('')
const projectId = ref('demo')
const name = ref('')
const alias = ref('')
const audio = ref<HTMLAudioElement | null>(null)

async function load() {
  error.value = ''
  try {
    const [characterResult, voiceResult] = await Promise.all([api.characters(), api.voices()])
    characters.value = characterResult.items
    voices.value = voiceResult.items
  } catch (e) {
    error.value = String(e)
  }
}

async function create() {
  if (!name.value.trim()) return
  error.value = ''
  try {
    await api.createCharacter({
      project_id: projectId.value,
      canonical_name: name.value.trim(),
      alias: alias.value.trim() || undefined,
    })
    name.value = ''
    alias.value = ''
    await load()
  } catch (e) {
    error.value = String(e)
  }
}

async function confirmCharacter(character: Character) {
  const voiceId = window.prompt('确认音色 ID', character.voice_id ?? voices.value[0]?.id ?? '')
  if (!voiceId) return
  try {
    await api.confirm(character.id, voiceId)
    await load()
  } catch (e) {
    error.value = String(e)
  }
}

async function revoiceCharacter(character: Character) {
  const voiceId = window.prompt('换音色 ID', character.voice_id ?? voices.value[0]?.id ?? '')
  if (!voiceId) return
  try {
    await api.revoice(character.id, voiceId, 'web-ui')
    await load()
  } catch (e) {
    error.value = String(e)
  }
}

async function preview(voiceId: string) {
  error.value = ''
  try {
    const blob = await api.preview('Hello from AIMultiTTS.', voiceId)
    if (audio.value) {
      audio.value.src = URL.createObjectURL(blob)
      await audio.value.play()
    }
  } catch (e) {
    error.value = String(e)
  }
}

onMounted(load)
</script>

<template>
  <div class="workbench">
    <div>
      <div v-if="error" class="error">{{ error }}</div>
      <div class="metrics">
        <div class="metric">
          <div class="metric-label">角色总数</div>
          <div class="metric-value">{{ characters.length }}</div>
        </div>
        <div class="metric">
          <div class="metric-label">已锁定</div>
          <div class="metric-value">{{ characters.filter((item) => item.locked).length }}</div>
        </div>
        <div class="metric">
          <div class="metric-label">音色条目</div>
          <div class="metric-value">{{ voices.length }}</div>
        </div>
      </div>

      <section class="card">
        <h2>角色音色绑定</h2>
        <table class="table">
          <thead>
            <tr>
              <th>角色 / 别名</th>
              <th>音色</th>
              <th>置信度</th>
              <th>状态</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="character in characters" :key="character.id">
              <td>{{ character.canonical_name }}</td>
              <td>{{ character.voice_id ?? '待确认' }}</td>
              <td>{{ character.confidence.toFixed(2) }}</td>
              <td>
                <span class="badge" :class="character.locked ? 'success' : 'warning'">
                  {{ character.locked ? `已锁定 v${character.version}` : '候选' }}
                </span>
              </td>
              <td>
                <div class="row">
                  <button v-if="!character.locked" @click="confirmCharacter(character)">确认</button>
                  <button v-else @click="revoiceCharacter(character)">换音色</button>
                  <button v-if="character.voice_id" @click="preview(character.voice_id)">试听</button>
                </div>
              </td>
            </tr>
            <tr v-if="characters.length === 0">
              <td colspan="5">暂无角色，请在下方添加。</td>
            </tr>
          </tbody>
        </table>
      </section>

      <section class="card">
        <h2>添加角色</h2>
        <div class="row">
          <input v-model="projectId" placeholder="project_id" style="max-width: 140px" />
          <input v-model="name" placeholder="角色名" style="max-width: 180px" />
          <input v-model="alias" placeholder="别名（可选）" style="max-width: 160px" />
          <button class="primary" @click="create">添加</button>
          <button @click="load">刷新</button>
        </div>
      </section>
    </div>

    <aside class="card">
      <h2>快速试听</h2>
      <div v-for="voice in voices.slice(0, 6)" :key="voice.id" class="card" style="margin-bottom: 8px">
        <div>{{ voice.display_name }}</div>
        <div style="color: var(--muted); font-size: 12px">{{ voice.language }} · {{ voice.backend }}</div>
        <button style="margin-top: 8px" @click="preview(voice.id)">试听</button>
      </div>
      <audio ref="audio" controls style="width: 100%; margin-top: 12px" />
    </aside>
  </div>
</template>
