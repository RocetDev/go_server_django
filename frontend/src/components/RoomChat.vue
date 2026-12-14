<script setup>
/**
 * Локальный чат партии: показывается рядом с доской в комнате.
 * Читать могут все, писать — только участники (canWrite).
 * Сообщения в хронологическом порядке, опрос раз в 2 секунды.
 */
import { nextTick, onMounted, onUnmounted, ref } from 'vue'
import { api } from '../api.js'

const props = defineProps({
  code: { type: String, required: true },
  canWrite: { type: Boolean, default: false },
})

const messages = ref([]) // старые сверху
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
    messages.value = (await api(`/api/rooms/${props.code}/chat/`)).slice().reverse()
    await scrollToBottom()
  } catch (e) {
    error.value = e.message
  }
}

async function poll() {
  try {
    const last = messages.value.length ? messages.value[messages.value.length - 1].id : 0
    const fresh = await api(`/api/rooms/${props.code}/chat/?after=${last}`)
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
    const msg = await api(`/api/rooms/${props.code}/chat/`, {
      method: 'POST',
      body: { text: text.value },
    })
    messages.value.push(msg)
    text.value = ''
    await scrollToBottom()
  } catch (e) {
    error.value = e.message
  }
}

onMounted(() => { loadInitial(); timer = setInterval(poll, 2000) })
onUnmounted(() => clearInterval(timer))
</script>

<template>
  <div class="chat-list room-chat-list" ref="listEl">
    <p v-if="!messages.length" class="muted">Сообщений пока нет.</p>
    <p v-for="m in messages" :key="m.id">
      <b>{{ m.username }}:</b> {{ m.text }}
    </p>
  </div>

  <p class="error" v-if="error">{{ error }}</p>

  <form v-if="canWrite" @submit.prevent="send" style="display:flex; gap:8px; margin-top:8px">
    <input v-model="text" maxlength="500" placeholder="Сообщение сопернику"
           style="flex:1; min-width: 0">
    <button class="primary">Отправить</button>
  </form>
  <p v-else class="muted" style="margin-top:8px">
    Писать в чат партии могут только её участники.
  </p>
</template>
