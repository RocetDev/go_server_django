<script setup>
/**
 * Экран игры: доска 9x9, ходы кликом, пас, сохранение/загрузка.
 * Игрок всегда играет чёрными против "белых" (второй игрок делает ход
 * вручную с того же устройства либо белые просто пасуют).
 */
import { computed, onMounted, onUnmounted, reactive, ref } from 'vue'
import { api } from '../api.js'
import { BLACK, WHITE, createGameState, pass, placeStone, playerScore } from '../go.js'

const state = reactive(createGameState('easy'))
const error = ref('')
const timePlayed = ref(0)
const busy = ref(false)
const message = ref('')

let timer = null

const humanColor = BLACK // человек играет чёрными
const myScore = computed(() => playerScore(state, humanColor))

onMounted(() => {
  timer = setInterval(() => {
    if (!state.finished) timePlayed.value++
  }, 1000)
})
onUnmounted(() => clearInterval(timer))

function newGame() {
  Object.assign(state, createGameState(state.level))
  timePlayed.value = 0
  error.value = ''
  message.value = 'Новая игра. Вы играете чёрными.'
}

function click(i, j) {
  if (state.finished) return
  error.value = ''
  try {
    Object.assign(state, placeStone(state, i, j, humanColor))
    // автоматический пас "противника" - чтобы партия шла в одиночку
    if (!state.finished) Object.assign(state, pass(state, WHITE))
  } catch (e) {
    error.value = e.message
  }
}

function doPass() {
  try {
    Object.assign(state, pass(state, humanColor))
    if (state.finished) finishGame()
  } catch (e) {
    error.value = e.message
  }
}

async function saveGame() {
  busy.value = true
  try {
    await api('/api/results/', {
      method: 'POST',
      body: { ...snapshot(), is_completed: state.finished },
    })
    message.value = 'Игра сохранена на сервере'
  } catch (e) {
    error.value = e.status === 401 ? 'Нужен вход в аккаунт' : e.message
  } finally {
    busy.value = false
  }
}

async function loadGame() {
  busy.value = true
  try {
    const data = await api('/api/results/latest/')
    Object.assign(state, {
      level: data.level,
      board: data.game_state.board,
      turn: data.game_state.turn,
      captures: data.game_state.captures,
      passes: data.game_state.passes ?? 0,
      finished: data.game_state.finished ?? data.is_completed,
    })
    timePlayed.value = data.time_played
    message.value = 'Загружено последнее сохранение'
  } catch (e) {
    error.value = e.status === 404 ? 'Сохранений нет' : e.message
  } finally {
    busy.value = false
  }
}

function snapshot() {
  return {
    game_state: {
      board: state.board, turn: state.turn, captures: state.captures,
      passes: state.passes, finished: state.finished,
    },
    score: myScore.value,
    level: state.level,
    time_played: timePlayed.value,
  }
}

/** Завершение партии: отправляем результат - попадёт в лидерборд. */
async function finishGame() {
  message.value = 'Игра завершена'
  try {
    await api('/api/results/', {
      method: 'POST',
      body: { ...snapshot(), is_completed: true },
    })
    message.value = 'Результат записан в таблицу лидеров'
  } catch { /* не авторизован - результат не отправлен */ }
}

function resign() {
  state.finished = true
  finishGame()
}
</script>

<template>
  <div style="display:flex; gap: 20px; flex-wrap: wrap">
    <table class="go-board">
      <tr v-for="(row, i) in state.board" :key="i">
        <td v-for="(cell, j) in row" :key="j" class="playable"
            @click="click(i, j)">
          <div v-if="cell" class="stone" :class="cell === 1 ? 'black' : 'white'"></div>
        </td>
      </tr>
    </table>

    <div class="card" style="min-width: 240px">
      <p><b>Уровень:</b>
        <select v-model="state.level" @change="newGame">
          <option value="easy">Лёгкий</option>
          <option value="medium">Средний</option>
          <option value="hard">Сложный</option>
        </select>
      </p>
      <p><b>Ваши очки:</b> {{ myScore }} (захвачено камней)</p>
      <p><b>Захваты:</b> чёрные {{ state.captures.b }} : {{ state.captures.w }} белые</p>
      <p><b>Время:</b> {{ Math.floor(timePlayed / 60) }}:{{ String(timePlayed % 60).padStart(2, '0') }}</p>
      <p v-if="state.finished" class="muted">Партия завершена (два паса / сдаться)</p>

      <p class="error" v-if="error">{{ error }}</p>
      <p class="muted" v-if="message">{{ message }}</p>

      <p>
        <button class="primary" :disabled="busy" @click="saveGame">Сохранить</button>
        <button :disabled="busy" @click="loadGame">Продолжить</button>
      </p>
      <p>
        <button :disabled="state.finished" @click="doPass">Пас</button>
        <button :disabled="state.finished" @click="resign">Сдаться</button>
        <button @click="newGame">Новая игра</button>
      </p>
      <p class="muted">Для сохранения и попадания в таблицу лидеров войдите в аккаунт.</p>
    </div>
  </div>
</template>
