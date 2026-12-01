<script setup lang="ts">
import { ref } from 'vue'
import { api } from '@/api/client'
import type { SegmentItem } from '@/types'

const text = ref('林黛玉道：“你来了。”她笑了。贾宝玉点点头。')
const maxChars = ref(160)
const items = ref<SegmentItem[]>([])
const error = ref('')

async function analyze() {
  error.value = ''
  try {
    items.value = (await api.segment(text.value, maxChars.value)).items
  } catch (e) {
    error.value = String(e)
  }
}
</script>

<template>
  <div>
    <div v-if="error" class="error">{{ error }}</div>
    <section class="card">
      <h2>预读文本分段</h2>
      <textarea v-model="text" />
      <div class="row" style="margin-top: 10px">
        <input v-model.number="maxChars" type="number" style="max-width: 120px" />
        <button class="primary" @click="analyze">分析</button>
      </div>
    </section>
    <section class="card">
      <h2>分段结果</h2>
      <table class="table">
        <thead>
          <tr>
            <th>类型</th>
            <th>说话人提示</th>
            <th>文本</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(item, index) in items" :key="index">
            <td>
              <span class="badge" :class="item.kind === 'dialogue' ? 'warning' : 'info'">
                {{ item.kind === 'dialogue' ? '对白' : '旁白' }}
              </span>
            </td>
            <td>{{ item.speaker_hint ?? '—' }}</td>
            <td>{{ item.text }}</td>
          </tr>
          <tr v-if="items.length === 0">
            <td colspan="3">点击"分析"查看结果。</td>
          </tr>
        </tbody>
      </table>
    </section>
  </div>
</template>
