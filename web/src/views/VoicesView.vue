<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { api } from '@/api/client'
import type { Voice } from '@/types'

const voices = ref<Voice[]>([])
const error = ref('')
const info = ref('')
const audio = ref<HTMLAudioElement | null>(null)

async function load() {
  error.value = ''
  try {
    voices.value = (await api.voices()).items
  } catch (e) {
    error.value = String(e)
  }
}

async function sync() {
  error.value = ''
  info.value = ''
  try {
    const result = await api.syncVoices()
    info.value = `同步完成：${JSON.stringify(result.synced)}`
    await load()
  } catch (e) {
    error.value = String(e)
  }
}

async function preview(voice: Voice) {
  error.value = ''
  try {
    const blob = await api.preview('Hello from AIMultiTTS.', voice.id)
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
  <div>
    <div v-if="error" class="error">{{ error }}</div>
    <div v-if="info" class="badge info">{{ info }}</div>
    <section class="card">
      <div class="row" style="justify-content: space-between">
        <h2 style="margin: 0">音色库（{{ voices.length }}）</h2>
        <div class="row">
          <button @click="sync">从 backend 同步</button>
          <button @click="load">刷新</button>
        </div>
      </div>
      <div style="display: grid; grid-template-columns: repeat(auto-fill, minmax(180px, 1fr)); gap: 12px; margin-top: 12px">
        <div v-for="voice in voices" :key="voice.id" class="card" style="margin: 0">
          <div style="font-weight: 500">{{ voice.display_name }}</div>
          <div style="color: var(--muted); font-size: 12px">{{ voice.language }} · {{ voice.backend }}</div>
          <div style="font-size: 12px; margin-top: 6px">{{ voice.license }}</div>
          <button style="margin-top: 8px" @click="preview(voice)">试听</button>
        </div>
      </div>
      <audio ref="audio" controls style="width: 100%; margin-top: 16px" />
    </section>
  </div>
</template>
