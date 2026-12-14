<script setup>
/**
 * Всё приложение на одной странице. Сетка:
 *
 *   +--------+------+
 *   |  game  | chat |
 *   +--------+------+
 *   | profile| rate |
 *   +--------+------+
 *
 * слева (узкая колонка): комнаты/игра, под ними профиль;
 * справа (широкая): чат, под ним рейтинг.
 * На экранах уже 900px блоки складываются в одну колонку (адаптив).
 * Гость видит все блоки, но вместо профиля — форму входа.
 */
import { auth, initAuth, logout } from './auth.js'
import GameScreen from './screens/GameScreen.vue'
import LeaderboardScreen from './screens/LeaderboardScreen.vue'
import ProfileScreen from './screens/ProfileScreen.vue'
import ChatScreen from './screens/ChatScreen.vue'
import LoginScreen from './screens/LoginScreen.vue'

initAuth() // подтягиваем профиль по сохранённому токену
</script>

<template>
  <header class="topbar">
    <h1>Го <span class="muted">— браузерная игра</span></h1>
    <span v-if="auth.user" class="muted">
      {{ auth.user.username }}
      <button @click="logout()">Выйти</button>
    </span>
  </header>

  <div class="layout">
    <!-- левая колонка: игра (комнаты) -->
    <section class="panel area-game">
      <GameScreen />
    </section>

    <!-- правая колонка: чат -->
    <aside class="panel area-chat">
      <ChatScreen />
    </aside>

    <!-- левая колонка, ниже: профиль (или вход) -->
    <section class="panel area-profile">
      <LoginScreen v-if="!auth.user" />
      <ProfileScreen v-else />
    </section>

    <!-- правая колонка, ниже: рейтинг -->
    <aside class="panel area-rating">
      <LeaderboardScreen />
    </aside>
  </div>
</template>
