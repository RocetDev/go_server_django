"""Правила игры "Го" на сервере (порт frontend/src/go.js).

Сервер — единственный источник истины: ход присылает клиент,
валидацию и применение правил выполняет этот модуль.

Коды клеток: 0 — пусто, 1 — чёрный, 2 — белый.
"""

EMPTY, BLACK, WHITE = 0, 1, 2

BOARD_SIZE = 9


def opponent(color):
    return WHITE if color == BLACK else BLACK


def create_board():
    return [[EMPTY] * BOARD_SIZE for _ in range(BOARD_SIZE)]


def create_game_state():
    return {
        'board': create_board(),
        'turn': BLACK,
        'captures': {'b': 0, 'w': 0},
        'passes': 0,
        'finished': False,
    }


def _neighbors(board, i, j):
    n = []
    if i > 0:
        n.append((i - 1, j))
    if i < len(board) - 1:
        n.append((i + 1, j))
    if j > 0:
        n.append((i, j - 1))
    if j < len(board) - 1:
        n.append((i, j + 1))
    return n


def _find_group(board, i, j):
    """Группа одного цвета с точкой (i, j) и число её свободий."""
    color = board[i][j]
    seen, stones, stack, liberties = set(), [], [(i, j)], 0
    while stack:
        x, y = stack.pop()
        if (x, y) in seen:
            continue
        seen.add((x, y))
        stones.append((x, y))
        for nx, ny in _neighbors(board, x, y):
            cell = board[nx][ny]
            if cell == EMPTY:
                liberties += 1
            elif cell == color and (nx, ny) not in seen:
                stack.append((nx, ny))
    return stones, liberties


def place_stone(state, i, j, color):
    """Применяет ход. Возвращает НОВЫЙ state или бросает ValueError.

    Правила: занятая клетка, не тот ход, захват групп без свободий,
    запрет суицида. (Ко-правило упрощено и не проверяется.)
    """
    if state.get('finished'):
        raise ValueError('Игра уже завершена')
    if state['turn'] != color:
        raise ValueError('Сейчас не ваш ход')
    board = [row[:] for row in state['board']]
    if board[i][j] != EMPTY:
        raise ValueError('Клетка занята')

    board[i][j] = color

    # соседние группы противника без свободий — захватываем
    captured = 0
    opp = opponent(color)
    checked = set()
    for nx, ny in _neighbors(board, i, j):
        if board[nx][ny] != opp or (nx, ny) in checked:
            continue
        stones, liberties = _find_group(board, nx, ny)
        checked.update(stones)
        if liberties == 0:
            for x, y in stones:
                board[x][y] = EMPTY
            captured += len(stones)

    # суицид: своя группа без свободий и ничего не захвачено
    own_stones, own_liberties = _find_group(board, i, j)
    if own_liberties == 0 and captured == 0:
        raise ValueError('Запрещённый ход: группа без свободий (суицид)')

    captures = dict(state['captures'])
    key = 'b' if color == BLACK else 'w'
    captures[key] += captured

    return {
        'board': board,
        'turn': opponent(color),
        'captures': captures,
        'passes': 0,
        'finished': False,
    }


def do_pass(state, color):
    """Пас; два паса подряд завершают партию."""
    if state.get('finished'):
        raise ValueError('Игра уже завершена')
    if state['turn'] != color:
        raise ValueError('Сейчас не ваш ход')
    passes = state['passes'] + 1
    return {
        'board': state['board'],
        'turn': opponent(color),
        'captures': state['captures'],
        'passes': passes,
        'finished': passes >= 2,
    }


def player_score(state, color):
    return state['captures']['b' if color == BLACK else 'w']
