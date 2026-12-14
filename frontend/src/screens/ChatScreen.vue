<script setup>
/**
 * Общий чат: читать могут все (в т.ч. гости), писать — только
 * авторизованные. Обновление раз в 3 секунды (?after=<id>).
 *
 * Сообщения хранятся в хронологическом порядке (старые сверху),
 * список - в скроллбоксе фиксированной высоты, автопрокрутка вниз.
 */
import { nextTick, onMounted, onUnmounted, ref } from 'vue'
import { api } from '../api.js'
import { auth } from '../auth.js'

const messages = ref([]) // хронологический порядок: старые сверху
const text = ref('')
const error = ref('')
const listEl = ref(null)
let timer = null

async function scrollToBottom() {
  await nextTick()
  if (listEl.value) listEl.value.scrollTop = listEl.value.scrollHeight
}

async function loadInitial() {
  try {
    // backend отдаёт список новыми вперёд - разворачиваем
    messages.value = (await api('/api/chat/')).slice().reverse()
    await scrollToBottom()
  } catch (e) {
    error.value = e.message
  }
}

async function poll() {
  try {
    // после последнего загруженного сообщения (самый большой id)
    const last = messages.value.length ? messages.value[messages.value.length - 1].id : 0
    const fresh = await api(`/api/chat/?after=${last}`)
    if (fresh.length) {
      messages.value.push(...fresh.slice().reverse())
      await scrollToBottom()
    }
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
    await scrollToBottom()
  } catch (e) {
    error.value = e.status === 401 ? 'Писать могут только авторизованные' : e.message
  }
}

onMounted(() => { loadInitial(); timer = setInterval(poll, 3000) })
onUnmounted(() => clearInterval(timer))
</script>

<template>
  <div class="card" style="max-width: 560px">
    <h2>Общий чат</h2>
    <div class="chat-list" ref="listEl">
      <p v-if="!messages.length" class="muted">Сообщений пока нет.</p>
      <p v-for="m in messages" :key="m.id">
        <b>{{ m.username }}:</b> {{ m.text }}
        <span class="muted">{{ new Date(m.created_at).toLocaleTimeString() }}</span>
      </p>
    </div>

    <p class="error" v-if="error">{{ error }}</p>

    <form v-if="auth.user" @submit.prevent="send" style="display:flex; gap:8px; margin-top:8px">
      <input v-model="text" maxlength="500" placeholder="Сообщение"
             style="flex:1">
      <button class="primary">Отправить</button>
    </form>
    <p v-else class="muted">Войдите, чтобы писать в чат (гости могут только читать).</p>
  </div>
</template>
