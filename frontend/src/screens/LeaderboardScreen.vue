<script setup>
/** Таблица лидеров. Доступна гостям. */
import { onMounted, ref } from 'vue'
import { api } from '../api.js'

const rows = ref([])
const error = ref('')

async function load() {
  error.value = ''
  try {
    rows.value = await api('/api/leaderboard/')
  } catch (e) {
    error.value = e.message
  }
}

onMounted(load)
</script>

<template>
  <div class="card">
    <h2>Таблица лидеров</h2>
    <p><button class="primary" @click="load">Обновить</button></p>
    <p class="error" v-if="error">{{ error }}</p>

    <table v-if="rows.length">
      <tr>
        <th>Место</th><th>Игрок</th><th>Лучший счёт</th><th>Партий</th><th>Последняя</th>
      </tr>
      <tr v-for="r in rows" :key="r.username">
        <td>{{ r.rank }}</td>
        <td>{{ r.username }}</td>
        <td>{{ r.score }}</td>
        <td>{{ r.games }}</td>
        <td>{{ new Date(r.date_achieved).toLocaleDateString('ru-RU') }}</td>
      </tr>
    </table>
    <p v-else class="muted">Пока нет завершённых партий.</p>
  </div>
</template>
