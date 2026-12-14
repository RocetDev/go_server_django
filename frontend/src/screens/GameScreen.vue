<script setup>
/**
 * Экран игры: лобби (список комнат, создание, вход по коду) и
 * сама партия в комнате мультиплеера.
 *
 * Создатель комнаты играет чёрными, второй участник — белыми.
 * Состояние доски опрашивается у сервера раз в 1.5 секунды.
 */
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { api } from '../api.js'
import { room, enterRoom, leaveRoom } from '../room.js'
import GoBoard from '../components/GoBoard.vue'
import RoomChat from '../components/RoomChat.vue'

const lobby = ref({ waiting: [], mine: null })
const joinCode = ref('')
const error = ref('')
const message = ref('')
const busy = ref(false)
const confirmResign = ref(false)
let pollTimer = null

onMounted(() => {
  refreshLobby()
  if (room.code) pollRoom()
  pollTimer = setInterval(() => {
    // в комнате - опрос партии, в лобби - обновление списка комнат
    if (room.code) pollRoom()
    else refreshLobby()
  }, room.code ? 1500 : 5000)
})
onUnmounted(() => clearInterval(pollTimer))

// --- Лобби ---------------------------------------------------------------
async function refreshLobby() {
  try { lobby.value = await api('/api/rooms/') } catch (e) { error.value = e.message }
}

async function createRoom() {
  busy.value = true
  error.value = ''
  try {
    const data = await api('/api/rooms/', { method: 'POST' })
    enterRoom(data.code)
    await pollRoom()
  } catch (e) {
    error.value = e.status === 401 ? 'Нужен вход в аккаунт' : e.message
  } finally { busy.value = false }
}

async function joinRoom(code) {
  if (!code) { error.value = 'Введите код комнаты'; return }
  busy.value = true
  error.value = ''
  try {
    await api(`/api/rooms/${code}/join/`, { method: 'POST' })
    enterRoom(code)
    await pollRoom()
  } catch (e) {
    error.value = e.status === 401 ? 'Нужен вход в аккаунт'
      : e.status === 404 ? 'Комната не найдена' : e.message
  } finally { busy.value = false }
}

async function pollRoom() {
  try {
    room.data = await api(`/api/rooms/${room.code}/`)
    if (room.data.status === 'playing' && !room.data.you) {
      // наблюдатель - просто смотрит
    }
  } catch (e) {
    if (e.status === 404) { leaveRoom(); refreshLobby() }
  }
}

// --- Партия ---------------------------------------------------------------
const board = computed(() => room.data?.board || [])
const finished = computed(() => !!room.data?.finished)
const yourTurn = computed(() => {
  if (!room.data || finished.value) return false
  if (!room.data.you) return false
  return (room.data.you === 'black') === (room.data.turn === 1)
})

const stoneOf = computed(() => (room.data?.you === 'black' ? 1 : 2))

async function click(i, j) {
  if (!yourTurn.value) return
  error.value = ''
  try {
    room.data = await api(`/api/rooms/${room.code}/move/`, {
      method: 'POST', body: { i, j },
    })
  } catch (e) { error.value = e.message }
}

async function doPass() {
  error.value = ''
  try {
    room.data = await api(`/api/rooms/${room.code}/pass_move/`, { method: 'POST' })
  } catch (e) { error.value = e.message }
}

function askResign() {
  confirmResign.value = true
}

async function doResign() {
  confirmResign.value = false
  error.value = ''
  try {
    room.data = await api(`/api/rooms/${room.code}/resign/`, { method: 'POST' })
  } catch (e) { error.value = e.message }
}

function backToLobby() {
  leaveRoom()
  message.value = ''
  refreshLobby()
}

const statusText = computed(() => {
  const d = room.data
  if (!d) return ''
  if (d.status === 'waiting')
    return `Ожидание соперника... Код комнаты: ${d.code} — передайте его противнику`
  if (d.status === 'finished') return 'Партия завершена'
  if (!d.you) return 'Наблюдение'
  return yourTurn.value ? 'Ваш ход' : 'Ход соперника...'
})
</script>

<template>
  <!-- ===== Лобби ===== -->
  <div v-if="!room.code" class="card">
    <h2>Комнаты</h2>
    <p>
      <button class="primary" :disabled="busy" @click="createRoom">
        Создать комнату (вы — чёрные)
      </button>
    </p>
    <p>
      <input v-model="joinCode" placeholder="Код комнаты" maxlength="4"
             style="text-transform: uppercase">
      <button :disabled="busy" @click="joinRoom(joinCode.trim().toUpperCase())">
        Войти по коду
      </button>
    </p>

    <h3>Открытые комнаты</h3>
    <p v-if="!lobby.waiting.length" class="muted">Нет комнат в ожидании соперника.</p>
    <table v-else>
      <tr><th>Код</th><th>Создал</th><th></th></tr>
      <tr v-for="r in lobby.waiting" :key="r.code">
        <td>{{ r.code }}</td>
        <td>{{ r.black }}</td>
        <td><button @click="joinRoom(r.code)">Войти (белые)</button></td>
      </tr>
    </table>

    <p class="error" v-if="error">{{ error }}</p>
  </div>

  <!-- ===== Партия: доска слева, инфо + чат партии справа ===== -->
  <div v-else class="room-layout">
    <div class="board-col">
      <GoBoard :board="board" @place="click" />
    </div>

    <div class="room-side">
    <div class="card">
      <p><b>Комната:</b> {{ room.code }}</p>
      <p><b>{{ statusText }}</b></p>
      <table style="margin: 8px 0">
        <tr>
          <td><span class="stone-dot black"></span> {{ room.data?.black || '...' }}</td>
          <td>{{ room.data?.captures?.b ?? 0 }}</td>
        </tr>
        <tr>
          <td><span class="stone-dot white"></span> {{ room.data?.white || '...' }}</td>
          <td>{{ room.data?.captures?.w ?? 0 }}</td>
        </tr>
      </table>
      <p class="muted">Число справа - захваченные камни (очки) игрока.</p>
      <p v-if="room.data?.you">
        <b>Вы:</b> {{ room.data.you === 'black' ? 'чёрные' : 'белые' }}
      </p>
      <p class="error" v-if="error">{{ error }}</p>
      <p class="muted" v-if="message">{{ message }}</p>

      <p v-if="!finished && room.data?.you">
        <button class="primary" :disabled="!yourTurn" @click="doPass">Пас</button>
      </p>
      <p v-if="!finished && room.data?.you" style="margin-top: 16px">
        <button class="danger" @click="askResign">Сдаться</button>
      </p>
      <p v-if="confirmResign" class="error">
        Точно сдаться? Партия завершится, соперник победит.
        <button class="danger" @click="doResign">Да, сдаюсь</button>
        <button @click="confirmResign = false">Нет</button>
      </p>
      <p v-if="finished" class="muted">
        Итог (территория + пленные): чёрные {{ room.data?.scores?.b ?? '-' }} :
        {{ room.data?.scores?.w ?? '-' }} белые.
        Результаты записаны в таблицу лидеров.
      </p>
      <p><button @click="backToLobby">В лобби</button></p>
    </div>

    <div class="card">
      <h3 style="margin-top: 0">Чат партии</h3>
      <RoomChat :key="room.code" :code="room.code"
                :can-write="!!room.data?.you && !finished" />
    </div>
    </div><!-- /room-side -->
  </div>
</template>
