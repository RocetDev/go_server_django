/**
 * Состояние текущей комнаты (чтобы не терять её при переключении вкладок).
 */
import { reactive } from 'vue'

export const room = reactive({ code: null, data: null })

export function enterRoom(code) {
  room.code = code
  room.data = null
}

export function leaveRoom() {
  room.code = null
  room.data = null
}
