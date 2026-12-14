<script setup>
/** Таблица лидеров: фильтры по уровню и дате. Доступна гостям. */
import { onMounted, ref } from 'vue'
import { api } from '../api.js'

const rows = ref([])
const level = ref('')
const after = ref('')
const before = ref('')
const error = ref('')

async function load() {
  error.value = ''
  try {
    const params = new URLSearchParams()
    if (level.value) params.set('level', level.value)
    if (after.value) params.set('after', after.value)
    if (before.value) params.set('before', before.value)
    rows.value = await api(`/api/leaderboard/?${params}`)
  } catch (e) {
    error.value = e.message
  }
}

onMounted(load)
</script>

<template>
  <div class="card">
    <h2>Таблица лидеров</h2>
    <p>
      Уровень:
      <select v-model="level">
        <option value="">любой</option>
        <option value="easy">Лёгкий</option>
        <option value="medium">Средний</option>
        <option value="hard">Сложный</option>
      </select>
      Дата от: <input type="date" v-model="after">
      до: <input type="date" v-model="before">
      <button class="primary" @click="load">Обновить</button>
    </p>
    <p class="error" v-if="error">{{ error }}</p>

    <table v-if="rows.length">
      <tr>
        <th>Место</th><th>Игрок</th><th>Очки</th>
        <th>Уровень</th><th>Дата</th>
      </tr>
      <tr v-for="r in rows" :key="r.rank + r.username">
        <td>{{ r.rank }}</td>
        <td>{{ r.username }}</td>
        <td>{{ r.score }}</td>
        <td>{{ r.level }}</td>
        <td>{{ new Date(r.date_achieved).toLocaleDateString() }}</td>
      </tr>
    </table>
    <p v-else class="muted">Пока нет завершённых партий.</p>
  </div>
</template>
