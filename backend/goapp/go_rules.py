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
    board = create_board()
    return {
        'board': board,
        'turn': BLACK,
        'captures': {'b': 0, 'w': 0},
        'passes': 0,
        'finished': False,
        # история позиций (строки доски) - нужна для правила ко
        'positions': [_board_str(board)],
    }


def _board_str(board):
    """Доска одной строкой - для сравнения позиций (правило ко)."""
    return ''.join(str(v) for row in board for v in row)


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
    запрет суицида, простое ко (как в эталонной реализации: новый ход
    не должен повторять позицию, которая была два хода назад).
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
        raise ValueError(
            'Суицидальный ход запрещён: у вашей группы не останется '
            'свободных пересечений (дамэ), и она не захватывает камни '
            'соперника.'
        )

    # простое ко: нельзя повторять позицию двухходовой давности.
    # positions[-1] - текущая позиция, positions[-2] - до последнего хода
    positions = state.get('positions') or [_board_str(state['board'])]
    new_str = _board_str(board)
    if len(positions) >= 2 and new_str == positions[-2]:
        raise ValueError('Правило ко: нельзя повторить предыдущую позицию')

    captures = dict(state['captures'])
    key = 'b' if color == BLACK else 'w'
    captures[key] += captured

    return {
        'board': board,
        'turn': opponent(color),
        'captures': captures,
        'passes': 0,
        'finished': False,
        'positions': positions + [new_str],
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
        'positions': state.get('positions', []),
    }


def player_score(state, color):
    return state['captures']['b' if color == BLACK else 'w']


def compute_territory(board):
    """Территория (японский подсчёт): пустая область, окружённая камнями
    только одного цвета, принадлежит этому цвету. Области, граничащие
    с обоими цветами (или ни с чем), ничейные. Возвращает {BLACK: n, WHITE: n}.
    """
    size = len(board)
    seen = [[False] * size for _ in range(size)]
    territory = {BLACK: 0, WHITE: 0}
    for si in range(size):
        for sj in range(size):
            if board[si][sj] != EMPTY or seen[si][sj]:
                continue
            # обход пустой области в ширину
            stack, cells, borders = [(si, sj)], 0, set()
            seen[si][sj] = True
            while stack:
                x, y = stack.pop()
                cells += 1
                for nx, ny in _neighbors(board, x, y):
                    v = board[nx][ny]
                    if v == EMPTY:
                        if not seen[nx][ny]:
                            seen[nx][ny] = True
                            stack.append((nx, ny))
                    else:
                        borders.add(v)
            if len(borders) == 1:
                territory[borders.pop()] += cells
    return territory


def final_scores(state):
    """Итоговый счёт партии: территория + захваченные камни (пленные).
    Вызывается при завершении партии (два паса или сдача)."""
    t = compute_territory(state['board'])
    return {
        'b': t[BLACK] + state['captures']['b'],
        'w': t[WHITE] + state['captures']['w'],
    }
