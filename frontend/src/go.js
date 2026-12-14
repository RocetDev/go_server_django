/**
 * Правила игры "Го" (упрощённые): захват групп без свободных
 * соседей (liberties), запрет хода в занятую клетку, два паса = конец.
 *
 * Коды клеток: 0 — пусто, 1 — чёрный, 2 — белый.
 */

export const EMPTY = 0, BLACK = 1, WHITE = 2

export function opponent(color) {
  return color === BLACK ? WHITE : BLACK
}

export function createBoard(size = 9) {
  return Array.from({ length: size }, () => Array(size).fill(EMPTY))
}

export function createGameState(level) {
  return {
    level,
    board: createBoard(9),
    turn: BLACK,             // 1 - ходят чёрные, 2 - белые
    captures: { b: 0, w: 0 },// сколько камней захватил каждый цвет
    passes: 0,
    finished: false,
  }
}

/** Соседние по стороне пересечения (в пределах доски). */
function neighbors(board, i, j) {
  const n = []
  if (i > 0) n.push([i - 1, j])
  if (i < board.length - 1) n.push([i + 1, j])
  if (j > 0) n.push([i, j - 1])
  if (j < board.length - 1) n.push([i, j + 1])
  return n
}

/**
 * Находит группу одного цвета, содержащую (i, j), и число её свободий.
 * Возвращает { stones: [[i,j],...], liberties: число }.
 */
export function findGroup(board, i, j) {
  const color = board[i][j]
  const seen = new Set()
  const stones = []
  const stack = [[i, j]]
  let liberties = 0

  while (stack.length) {
    const [x, y] = stack.pop()
    const key = x * 100 + y
    if (seen.has(key)) continue
    seen.add(key)
    stones.push([x, y])

    for (const [nx, ny] of neighbors(board, x, y)) {
      const cell = board[nx][ny]
      if (cell === EMPTY) liberties++
      else if (cell === color && !seen.has(nx * 100 + ny)) stack.push([nx, ny])
    }
  }
  return { stones, liberties }
}

/**
 * Пытается сделать ход цветом color в точку (i, j).
 * Возвращает новый state или бросает Error с текстом причины.
 * Реализованы правила: занятая клетка, захват групп без свободий,
 * запрет суицида. (Ко-правило упрощено и не проверяется.)
 */
export function placeStone(state, i, j, color) {
  if (state.finished) throw new Error('Игра уже завершена')
  if (state.turn !== color) throw new Error('Сейчас не ваш ход')
  if (state.board[i][j] !== EMPTY) throw new Error('Клетка занята')

  const board = state.board.map(row => row.slice())
  board[i][j] = color

  // проверяем соседние группы противника: без свободий — снимаем
  let captured = 0
  const opp = opponent(color)
  const checked = new Set()
  for (const [nx, ny] of neighbors(board, i, j)) {
    if (board[nx][ny] !== opp) continue
    const key = nx * 100 + ny
    if (checked.has(key)) continue
    const group = findGroup(board, nx, ny)
    group.stones.forEach(([x, y]) => checked.add(x * 100 + y))
    if (group.liberties === 0) {
      group.stones.forEach(([x, y]) => (board[x][y] = EMPTY))
      captured += group.stones.length
    }
  }

  // суицид: своя группа без свободий и ничего не захвачено
  const own = findGroup(board, i, j)
  if (own.liberties === 0 && captured === 0) {
    throw new Error('Запрещённый ход: группа без свободий (суицид)')
  }

  const captures = { ...state.captures }
  if (color === BLACK) captures.b += captured
  else captures.w += captured

  return { ...state, board, captures, turn: opp, passes: 0 }
}

/** Пас: два паса подряд завершают игру. */
export function pass(state, color) {
  if (state.finished) throw new Error('Игра уже завершена')
  return {
    ...state,
    turn: opponent(color),
    passes: state.passes + 1,
    finished: state.passes + 1 >= 2,
  }
}

/** Очки игрока color = число захваченных им камней. */
export function playerScore(state, color) {
  return color === BLACK ? state.captures.b : state.captures.w
}
