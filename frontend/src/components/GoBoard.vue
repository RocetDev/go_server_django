<script setup>
/**
 * Доска для го в SVG (подход как в эталонной реализации):
 * - деревянная подложка со скруглёнными углами;
 * - камни ставятся на ПЕРЕСЕЧЕНИЯ линий, радиус = 0.46 * шаг;
 * - клик: ищем ближайшее пересечение, отбрасываем клики дальше
 *   0.48 шага от него;
 * - координаты: буквы A..J (без I) сверху и снизу, цифры 9..1
 *   слева и справа;
 * - хоси (звёздные точки) для доски 9x9;
 * - призрак камня при наведении на пересечение.
 */
import { computed } from 'vue'

const SIZE = 9
const CELL = 48   // шаг между линиями
const MARGIN = 40 // отступ от края доски до крайней линии

const W = MARGIN * 2 + CELL * (SIZE - 1)
const LETTERS = 'ABCDEFGHJ' // без I, как принято в го
const ROWS = Array.from({ length: SIZE }, (_, i) => SIZE - i)

const props = defineProps({ board: { type: Array, required: true } })
const emit = defineEmits(['place'])

// хоси (звёздные точки): 9x9 -> углы на 2-2 и центр
const hoshi = computed(() => {
  const d = 2
  const e = [d, SIZE - 1 - d]
  const pts = new Set()
  for (const a of e) for (const b of e) pts.add(`${a}:${b}`)
  if (SIZE % 2 === 1) {
    const c = (SIZE - 1) / 2
    pts.add(`${c}:${c}`)
  }
  return [...pts].map((s) => s.split(':').map(Number))
})

const px = (v) => MARGIN + v * CELL

function onClick(ev) {
  const rect = ev.currentTarget.getBoundingClientRect()
  const scale = W / rect.width
  const mx = (ev.clientX - rect.left) * scale
  const my = (ev.clientY - rect.top) * scale
  const gx = Math.round((mx - MARGIN) / CELL)
  const gy = Math.round((my - MARGIN) / CELL)
  if (gx < 0 || gy < 0 || gx >= SIZE || gy >= SIZE) return
  // клик должен быть рядом с пересечением, а не где попало
  const dist = Math.hypot(mx - px(gx), my - px(gy))
  if (dist > CELL * 0.48) return
  emit('place', gy, gx) // i - строка, j - столбец
}

const stones = computed(() => {
  const out = []
  props.board.forEach((row, i) =>
    row.forEach((cell, j) => {
      if (cell) out.push({ i, j, color: cell === 1 ? 'black' : 'white' })
    }),
  )
  return out
})
</script>

<template>
  <svg :viewBox="`0 0 ${W} ${W}`" class="goban" @click="onClick">
    <defs>
      <radialGradient id="stone-black" cx="0.35" cy="0.35" r="0.9">
        <stop offset="0%" stop-color="#6e6e6e" />
        <stop offset="100%" stop-color="#000" />
      </radialGradient>
      <radialGradient id="stone-white" cx="0.35" cy="0.35" r="0.9">
        <stop offset="0%" stop-color="#ffffff" />
        <stop offset="100%" stop-color="#c9c9c9" />
      </radialGradient>
    </defs>

    <!-- деревянная подложка -->
    <rect :width="W" :height="W" rx="10" fill="#dcb35c" />

    <!-- сетка линий -->
    <line v-for="i in SIZE" :key="'h' + i" class="grid"
          :x1="MARGIN" :y1="px(i - 1)" :x2="W - MARGIN" :y2="px(i - 1)" />
    <line v-for="i in SIZE" :key="'v' + i" class="grid"
          :x1="px(i - 1)" :y1="MARGIN" :x2="px(i - 1)" :y2="W - MARGIN" />

    <!-- хоси -->
    <circle v-for="([hx, hy], k) in hoshi" :key="'s' + k"
            :cx="px(hx)" :cy="px(hy)" r="3.4" fill="#5b4318" />

    <!-- координаты: буквы сверху/снизу, цифры слева/справа -->
    <text v-for="(ch, k) in LETTERS" :key="'ct' + k" class="coord"
          text-anchor="middle" :x="px(k)" :y="MARGIN - 14">{{ ch }}</text>
    <text v-for="(ch, k) in LETTERS" :key="'cb' + k" class="coord"
          text-anchor="middle" :x="px(k)" :y="W - MARGIN + 24">{{ ch }}</text>
    <text v-for="n in ROWS" :key="'nl' + n" class="coord"
          text-anchor="middle" :x="MARGIN - 20" :y="px(SIZE - n) + 4">{{ n }}</text>
    <text v-for="n in ROWS" :key="'nr' + n" class="coord"
          text-anchor="middle" :x="W - MARGIN + 20" :y="px(SIZE - n) + 4">{{ n }}</text>

    <!-- камни на пересечениях -->
    <g v-for="s in stones" :key="s.i + '-' + s.j">
      <circle :cx="px(s.j)" :cy="px(s.i)" :r="CELL * 0.46"
              :fill="s.color === 'black' ? 'url(#stone-black)' : 'url(#stone-white)'"
              :stroke="s.color === 'black' ? '#000' : '#8f8f8f'" stroke-width="1.5" />
    </g>

    <!-- зоны наведения: призрак камня (клик обрабатывает сам <svg>) -->
    <g v-for="i in SIZE" :key="'gr' + i">
      <g v-for="j in SIZE" :key="'gc' + j" class="slot"
         :transform="`translate(${px(j - 1)}, ${px(i - 1)})`">
        <circle class="ghost" :r="CELL * 0.44" fill="#000" />
        <rect :x="-CELL / 2" :y="-CELL / 2" :width="CELL" :height="CELL"
              fill="transparent" />
      </g>
    </g>
  </svg>
</template>
