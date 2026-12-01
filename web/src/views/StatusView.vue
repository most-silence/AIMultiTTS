<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { api } from '@/api/client'
import type { Health } from '@/types'

const health = ref<Health | null>(null)
const error = ref('')

async function load() {
  error.value = ''
  try {
    health.value = await api.health()
  } catch (e) {
    error.value = String(e)
  }
}

onMounted(load)
</script>

<template>
  <div>
    <div v-if="error" class="error">{{ error }}</div>
    <section class="card">
      <div class="row" style="justify-content: space-between">
        <h2 style="margin: 0">服务状态</h2>
        <button @click="load">刷新</button>
      </div>
      <div class="metrics" style="margin-top: 12px">
        <div class="metric">
          <div class="metric-label">状态</div>
          <div class="metric-value">{{ health?.status ?? '—' }}</div>
        </div>
        <div class="metric">
          <div class="metric-label">缓存条目</div>
          <div class="metric-value">{{ health?.cache.count ?? 0 }}</div>
        </div>
        <div class="metric">
          <div class="metric-label">缓存命中</div>
          <div class="metric-value">{{ health?.cache.hits ?? 0 }}</div>
        </div>
      </div>
      <h2>已加载 backend</h2>
      <div class="row">
        <span v-for="backend in health?.backends ?? []" :key="backend" class="badge info">
          {{ backend }}
        </span>
      </div>
      <h2 style="margin-top: 16px">缓存详情</h2>
      <table class="table">
        <tbody>
          <tr><td>命中</td><td>{{ health?.cache.hits ?? 0 }}</td></tr>
          <tr><td>未命中</td><td>{{ health?.cache.misses ?? 0 }}</td></tr>
          <tr><td>大小上限</td><td>{{ Math.round((health?.cache.size_limit_bytes ?? 0) / 1024 / 1024) }} MB</td></tr>
        </tbody>
      </table>
    </section>
  </div>
</template>
