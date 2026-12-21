"""Replay face turns and the robot's wrist/gripper commands on 54 stickers."""

FACES = "URFDLB"
SOLVED = "".join(face * 9 for face in FACES)


def _stickers():
    # World axes point right, up and forward. Read each face from the outside.
    for index in range(6):
        for row in (-1, 0, 1):
            for col in (-1, 0, 1):
                positions = ((col, 1, row), (1, -row, -col), (col, -row, 1),
                             (col, -1, -row), (-1, -row, col), (-col, -row, -1))
                yield positions[index]


_POSITIONS = tuple(_stickers())
_NORMALS = _POSITIONS[4::9]
_STICKERS = tuple((p, _NORMALS[i // 9]) for i, p in enumerate(_POSITIONS))


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def _clockwise(vector, axis):
    # The parallel component stays fixed. Rotate the perpendicular part by -90°.
    x, y, z = vector
    a, b, c = axis
    d = _dot(vector, axis)
    return (d*a + y*c - z*b, d*b + z*a - x*c, d*c + x*b - y*a)


def _permutation(face, whole):
    axis = _NORMALS[FACES.index(face)]
    sources = list(range(54))
    for i, (pos, normal) in enumerate(_STICKERS):
        if whole or _dot(pos, axis) == 1:
            dest = (_clockwise(pos, axis), _clockwise(normal, axis))
            sources[_STICKERS.index(dest)] = i
    return tuple(sources)


_TURNS = {(face, whole): _permutation(face, whole)
          for face in FACES for whole in (False, True)}


def turn(state, face, quarters, whole=False):
    order = _TURNS[face, whole]
    for _ in range(quarters % 4):
        state = "".join(state[i] for i in order)
    return state


def apply_moves(state, moves):
    for face, count in moves:
        state = turn(state, face, int(count))
    return state


def replay(state, commands):
    """Track holding hands and orientation independently of the planner's rewrites."""
    closed = {"L", "R"}
    moves = []
    frames = [state]
    for part, action, *args in commands:
        side, joint = part
        if joint == "H":
            if action not in ("open", "close") or (action == "open") != (side in closed):
                raise ValueError("Inconsistent gripper sequence")
            if action == "open":
                closed.remove(side)
            else:
                closed.add(side)
            if not closed:
                raise ValueError("Both grippers open")
        elif joint == "W" and side in closed:
            # A free wrist resets without moving stickers. A sole grip rotates
            # the whole cube. With both hands closed only the near layer turns.
            face = {"L": "D", "R": "B"}[side]
            quarters = (-args[0] // 90) % 4
            if len(closed) == 2:
                moves.append(state[FACES.index(face) * 9 + 4] + str(quarters))
            state = turn(state, face, quarters, whole=len(closed) == 1)
        frames.append(state)
    if closed != {"L", "R"}:
        raise ValueError("Unfinished grip change")
    return moves, frames


def is_solved(state):
    # The last handoff may have changed which color points up.
    return all(len(set(state[start:start + 9])) == 1 for start in range(0, 54, 9))
