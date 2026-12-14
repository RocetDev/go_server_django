<script setup>
/**
 * Доска для го: камни ставятся на ПЕРЕСЕЧЕНИЯХ линий (как в настоящем го),
 * а не в клетки. Сетка 9x9 линий, координаты по сторонам:
 * сверху/снизу - буквы (A..J, буква I традиционно пропускается),
 * слева/справа - цифры (9 сверху до 1 снизу).
 */
const SIZE = 9
const STEP = 48   // расстояние между линиями, px
const PAD = 26    // отступ от края доски до крайней линии, px
const STONE = 40  // диаметр камня, px

const COLS = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'J'] // без I
const ROWS = [9, 8, 7, 6, 5, 4, 3, 2, 1] // сверху вниз

// хоси (звёздные точки) для доски 9x9
const STARS = [[2, 2], [2, 6], [4, 4], [6, 2], [6, 6]]

defineProps({ board: { type: Array, required: true } })
const emit = defineEmits(['place'])

// координаты центра пересечения (i - строка, j - столбец)
const cx = (j) => PAD + j * STEP - STONE / 2
const cy = (i) => PAD + i * STEP - STONE / 2
</script>

<template>
  <div class="board-outer">
    <!-- буквы сверху -->
    <div class="coord-row">
      <span v-for="c in COLS" :key="'t' + c">{{ c }}</span>
    </div>

    <div class="board-mid">
      <!-- цифры слева -->
      <div class="coord-col">
        <span v-for="n in ROWS" :key="'l' + n">{{ n }}</span>
      </div>

      <div class="go-board">
        <!-- звёздные точки -->
        <span v-for="([i, j], k) in STARS" :key="'s' + k" class="star"
              :style="{ left: cx(j) + 'px', top: cy(i) + 'px' }"></span>

        <!-- камни на пересечениях -->
        <template v-for="(row, i) in board" :key="'r' + i">
          <div v-for="(cell, j) in row" :key="i + '-' + j" v-show="cell"
               class="stone" :class="cell === 1 ? 'black' : 'white'"
               :style="{ left: cx(j) + 'px', top: cy(i) + 'px' }"></div>
        </template>

        <!-- зоны клика по пересечениям -->
        <template v-for="i in SIZE" :key="'ri' + i">
          <div v-for="j in SIZE" :key="'ci' + j" class="slot"
               :style="{ left: cx(j - 1) + 'px', top: cy(i - 1) + 'px' }"
               @click="emit('place', i - 1, j - 1)"></div>
        </template>
      </div>

      <!-- цифры справа -->
      <div class="coord-col">
        <span v-for="n in ROWS" :key="'r' + n">{{ n }}</span>
      </div>
    </div>

    <!-- буквы снизу -->
    <div class="coord-row">
      <span v-for="c in COLS" :key="'b' + c">{{ c }}</span>
    </div>
  </div>
</template>
