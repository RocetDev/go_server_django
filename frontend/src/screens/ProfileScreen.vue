<script setup>
/** Профиль: просмотр и редактирование своих данных. */
import { onMounted, ref } from 'vue'
import { api } from '../api.js'
import { auth } from '../auth.js'

const bio = ref('')
const dateOfBirth = ref('')
const avatarFile = ref(null)
const error = ref('')
const message = ref('')

onMounted(async () => {
  try {
    const p = await api('/api/profile/')
    bio.value = p.bio || ''
    dateOfBirth.value = p.date_of_birth || ''
  } catch (e) {
    error.value = e.message
  }
})

async function save() {
  error.value = ''
  message.value = ''
  try {
    const form = new FormData()
    form.append('bio', bio.value)
    form.append('date_of_birth', dateOfBirth.value || '')
    if (avatarFile.value) form.append('avatar', avatarFile.value)
    auth.user = await api('/api/profile/', { method: 'PATCH', body: form, form: true })
    message.value = 'Профиль сохранён'
  } catch (e) {
    error.value = e.message
  }
}
</script>

<template>
  <div class="card" style="max-width: 460px">
    <h2>Профиль: {{ auth.user?.username }}</h2>
    <p>
      <img v-if="auth.user?.avatar" :src="auth.user.avatar"
           alt="avatar" style="width:72px; height:72px; border-radius:50%">
    </p>
    <p>
      <label>Аватар: </label>
      <input type="file" accept="image/*"
             @change="e => avatarFile = e.target.files[0]">
    </p>
    <p><textarea v-model="bio" rows="3" placeholder="О себе"
                 style="width: 100%"></textarea></p>
    <p>
      <label>Дата рождения: </label>
      <input type="date" v-model="dateOfBirth">
    </p>
    <p class="error" v-if="error">{{ error }}</p>
    <p class="muted" v-if="message">{{ message }}</p>
    <button class="primary" @click="save">Сохранить</button>
  </div>
</template>
