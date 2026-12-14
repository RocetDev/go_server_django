<script setup>
/** Корневой компонент: навигация по экранам + проверка доступа. */
import { ref } from 'vue'
import { auth, initAuth, logout } from './auth.js'
import LoginScreen from './screens/LoginScreen.vue'
import GameScreen from './screens/GameScreen.vue'
import LeaderboardScreen from './screens/LeaderboardScreen.vue'
import ProfileScreen from './screens/ProfileScreen.vue'
import ChatScreen from './screens/ChatScreen.vue'

initAuth() // подтягиваем профиль по сохранённому токену

const screen = ref('leaderboard')

// гости видят только лидерборд и чат (read-only)
function canSee(name) {
  if (name === 'leaderboard' || name === 'chat') return true
  return !!auth.user
}

function go(name) {
  if (!canSee(name)) { screen.value = 'login'; return }
  screen.value = name
}

function onLoggedOut() {
  logout()
  screen.value = 'leaderboard'
}
</script>

<template>
  <h1>Го <span class="muted">— браузерная игра</span></h1>

  <nav class="tabs">
    <button :class="{ active: screen === 'game' }" @click="go('game')">Игра</button>
    <button :class="{ active: screen === 'leaderboard' }" @click="go('leaderboard')">Лидеры</button>
    <button :class="{ active: screen === 'chat' }" @click="go('chat')">Чат</button>
    <button v-if="auth.user" :class="{ active: screen === 'profile' }" @click="go('profile')">Профиль</button>
    <span v-if="auth.user" class="muted" style="align-self:center">
      {{ auth.user.username }}
      <button @click="onLoggedOut">Выйти</button>
    </span>
    <button v-else :class="{ active: screen === 'login' }" @click="go('login')">Войти</button>
  </nav>

  <LoginScreen v-if="screen === 'login'" @logged="go('game')" />
  <GameScreen v-else-if="screen === 'game'" />
  <LeaderboardScreen v-else-if="screen === 'leaderboard'" />
  <ProfileScreen v-else-if="screen === 'profile'" />
  <ChatScreen v-else-if="screen === 'chat'" />
</template>
