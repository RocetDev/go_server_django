<script setup>
/** Экран входа и регистрации. */
import { ref } from 'vue'
import { login, register } from '../auth.js'

const emit = defineEmits(['logged'])

const mode = ref('login') // 'login' | 'register'
const username = ref('')
const password = ref('')
const error = ref('')
const busy = ref(false)

async function submit() {
  error.value = ''
  busy.value = true
  try {
    if (mode.value === 'login') await login(username.value, password.value)
    else await register(username.value, password.value)
    emit('logged')
  } catch (e) {
    error.value = String(e.message || e)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <div class="card" style="max-width: 380px">
    <h2>{{ mode === 'login' ? 'Вход' : 'Регистрация' }}</h2>

    <form @submit.prevent="submit">
      <p><input v-model="username" placeholder="Логин" required></p>
      <p>
        <input v-model="password" type="password" placeholder="Пароль"
               minlength="8" required>
      </p>
      <p class="error" v-if="error">{{ error }}</p>
      <button class="primary" :disabled="busy">
        {{ mode === 'login' ? 'Войти' : 'Зарегистрироваться' }}
      </button>
    </form>

    <p class="muted" style="margin-top: 12px">
      <a href="#" @click.prevent="mode = mode === 'login' ? 'register' : 'login'">
        {{ mode === 'login' ? 'Создать аккаунт' : 'У меня уже есть аккаунт' }}
      </a>
    </p>
  </div>
</template>
