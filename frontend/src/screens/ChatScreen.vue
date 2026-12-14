<script setup>
/**
 * Общий чат: читать могут все (в т.ч. гости), писать — только
 * авторизованные. Обновление раз в 3 секунды (?after=<id>).
 */
import { onMounted, onUnmounted, ref } from 'vue'
import { api } from '../api.js'
import { auth } from '../auth.js'

const messages = ref([])
const text = ref('')
const error = ref('')
let timer = null

async function poll() {
  try {
    const last = messages.value.length ? messages.value[0].id : 0
    const fresh = await api(`/api/chat/?after=${last}`)
    if (fresh.length) messages.value = [...fresh.reverse(), ...messages.value]
  } catch (e) {
    error.value = e.message
  }
}

async function send() {
  if (!text.value.trim()) return
  error.value = ''
  try {
    const msg = await api('/api/chat/', { method: 'POST', body: { text: text.value } })
    messages.value.push(msg)
    text.value = ''
  } catch (e) {
    error.value = e.status === 401 ? 'Писать могут только авторизованные' : e.message
  }
}

onMounted(() => { poll(); timer = setInterval(poll, 3000) })
onUnmounted(() => clearInterval(timer))
</script>

<template>
  <div class="card" style="max-width: 560px">
    <h2>Общий чат</h2>
    <div class="chat-list">
      <p v-if="!messages.length" class="muted">Сообщений пока нет.</p>
      <p v-for="m in messages" :key="m.id">
        <b>{{ m.username }}:</b> {{ m.text }}
        <span class="muted">{{ new Date(m.created_at).toLocaleTimeString() }}</span>
      </p>
    </div>

    <p class="error" v-if="error">{{ error }}</p>

    <form v-if="auth.user" @submit.prevent="send" style="display:flex; gap:8px">
      <input v-model="text" maxlength="500" placeholder="Сообщение"
             style="flex:1">
      <button class="primary">Отправить</button>
    </form>
    <p v-else class="muted">Войдите, чтобы писать в чат (гости могут только читать).</p>
  </div>
</template>
