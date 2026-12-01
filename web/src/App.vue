<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import CharactersView from '@/views/CharactersView.vue'
import VoicesView from '@/views/VoicesView.vue'
import SegmentsView from '@/views/SegmentsView.vue'
import StatusView from '@/views/StatusView.vue'
import { api } from '@/api/client'
import type { Health } from '@/types'

const tabs = [
  { key: 'characters', label: '角色音色', component: CharactersView },
  { key: 'voices', label: '音色库', component: VoicesView },
  { key: 'segments', label: '预读分段', component: SegmentsView },
  { key: 'status', label: '服务状态', component: StatusView },
]

const active = ref('characters')
const current = computed(() => tabs.find((tab) => tab.key === active.value)!.component)
const health = ref<Health | null>(null)

onMounted(async () => {
  try {
    health.value = await api.health()
  } catch {
    health.value = null
  }
})
</script>

<template>
  <div class="app-shell">
    <aside class="sidebar">
      <div class="brand">AIMultiTTS</div>
      <button
        v-for="tab in tabs"
        :key="tab.key"
        class="nav-item"
        :class="{ active: active === tab.key }"
        @click="active = tab.key"
      >
        {{ tab.label }}
      </button>
    </aside>
    <main class="main">
      <div class="topbar">
        <h1>{{ tabs.find((tab) => tab.key === active)?.label }}</h1>
        <div>
          <span
            class="status-dot"
            :style="{
              background: health?.status === 'ok' ? 'var(--success-text)' : 'var(--danger-text)',
            }"
          />
          {{ health ? `v${health.version} · ${health.backends.length} backend` : '服务未连接' }}
        </div>
      </div>
      <component :is="current" />
    </main>
  </div>
</template>
