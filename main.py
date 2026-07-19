# KungFu Chess Server - Business Logic (CTD, Part A)
# Repository: https://github.com/Tehila-Youngewirth/kungfu-chess
import sys

CELL_SIZE = 100
JUMP_DURATION = 1000
MOVE_MS_PER_CELL = 1000
VALID_COLORS = {"w", "b"}
VALID_PIECES = {"K", "Q", "R", "B", "N", "P"}
SLIDING_PIECES = {"R", "B", "Q"}


def is_valid_token(token):
    if token == ".":
        return True
    return len(token) == 2 and token[0] in VALID_COLORS and token[1] in VALID_PIECES


def split_sections(lines):
    board_lines = []
    command_lines = []
    section = None

    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        if stripped == "Board:":
            section = "board"
            continue
        if stripped == "Commands:":
            section = "commands"
            continue
        if section == "board":
            board_lines.append(stripped)
        elif section == "commands":
            command_lines.append(stripped)

    return board_lines, command_lines


def parse_board(board_lines):
    rows = []
    for line in board_lines:
        tokens = line.split()
        for token in tokens:
            if not is_valid_token(token):
                raise ValueError("ERROR UNKNOWN_TOKEN")
        rows.append(tokens)

    if rows:
        width = len(rows[0])
        for row in rows:
            if len(row) != width:
                raise ValueError("ERROR ROW_WIDTH_MISMATCH")

    return rows


def build_pieces(grid):
    pieces = {}
    for r, row in enumerate(grid):
        for c, token in enumerate(row):
            if token != ".":
                pieces[(r, c)] = token
    return pieces


def format_board(pieces, num_rows, num_cols):
    lines = []
    for r in range(num_rows):
        row_tokens = [pieces.get((r, c), ".") for c in range(num_cols)]
        lines.append(" ".join(row_tokens))
    return "\n".join(lines)


def same_color(token_a, token_b):
    return token_a[0] == token_b[0]


def pawn_forward(color):
    return -1 if color == "w" else 1


def pawn_start_row(color, num_rows):
    return num_rows - 2 if color == "w" else 1


def is_legal_shape(piece_token, source, dest, num_rows, is_capture):
    piece_letter = piece_token[1]
    color = piece_token[0]
    dr = dest[0] - source[0]
    dc = dest[1] - source[1]

    if dr == 0 and dc == 0:
        return False

    if piece_letter == "K":
        return max(abs(dr), abs(dc)) == 1

    if piece_letter == "R":
        return dr == 0 or dc == 0

    if piece_letter == "B":
        return abs(dr) == abs(dc)

    if piece_letter == "Q":
        return dr == 0 or dc == 0 or abs(dr) == abs(dc)

    if piece_letter == "N":
        return (abs(dr), abs(dc)) in {(1, 2), (2, 1)}

    if piece_letter == "P":
        forward = pawn_forward(color)
        start_row = pawn_start_row(color, num_rows)
        if dc == 0 and dr == forward and not is_capture:
            return True
        if dc == 0 and dr == 2 * forward and source[0] == start_row and not is_capture:
            return True
        if abs(dc) == 1 and dr == forward and is_capture:
            return True
        return False

    return False


def path_is_clear(pieces, source, dest):
    step_r = (dest[0] > source[0]) - (dest[0] < source[0])
    step_c = (dest[1] > source[1]) - (dest[1] < source[1])

    r, c = source[0] + step_r, source[1] + step_c
    while (r, c) != dest:
        if (r, c) in pieces:
            return False
        r += step_r
        c += step_c

    return True


def path_cells(piece_letter, source, dest):
    if piece_letter == "N":
        return [source, dest]

    step_r = (dest[0] > source[0]) - (dest[0] < source[0])
    step_c = (dest[1] > source[1]) - (dest[1] < source[1])

    cells = [source]
    r, c = source
    while (r, c) != dest:
        r += step_r
        c += step_c
        cells.append((r, c))
    return cells


def needs_clear_path(piece_letter, dr, dc):
    if piece_letter in SLIDING_PIECES:
        return True
    if piece_letter == "P" and max(abs(dr), abs(dc)) == 2:
        return True
    return False


class GameState:
    def __init__(self, grid):
        self.num_rows = len(grid)
        self.num_cols = len(grid[0]) if grid else 0
        self.pieces = build_pieces(grid)
        self.selected_cell = None
        self.clock = 0
        self.pending_moves = []
        self.next_move_id = 0
        self.game_over = False
        self.jumps = []

    def in_bounds(self, row, col):
        return 0 <= row < self.num_rows and 0 <= col < self.num_cols

    def is_moving(self, cell):
        return any(m["source"] == cell for m in self.pending_moves)

    def active_jump_at(self, cell, time):
        for jump in self.jumps:
            if jump["cell"] == cell and jump["start"] <= time <= jump["end"]:
                return jump
        return None

    def handle_click(self, x, y):
        if self.game_over:
            return

        row = y // CELL_SIZE
        col = x // CELL_SIZE

        if not self.in_bounds(row, col):
            return

        cell = (row, col)

        if self.selected_cell is None:
            if cell in self.pieces:
                self.selected_cell = cell
            return

        if cell in self.pieces and same_color(self.pieces[self.selected_cell], self.pieces[cell]):
            self.selected_cell = cell
            return

        source = self.selected_cell
        piece_token = self.pieces[source]
        piece_letter = piece_token[1]
        dr = cell[0] - source[0]
        dc = cell[1] - source[1]
        is_capture = cell in self.pieces

        self.selected_cell = None

        if not is_legal_shape(piece_token, source, cell, self.num_rows, is_capture):
            return

        if needs_clear_path(piece_letter, dr, dc) and not path_is_clear(self.pieces, source, cell):
            return

        distance = max(abs(dr), abs(dc))
        duration = distance * MOVE_MS_PER_CELL
        cells = path_cells(piece_letter, source, cell)

        self.pending_moves.append({
            "id": self.next_move_id,
            "piece": piece_token,
            "source": source,
            "dest": cell,
            "start": self.clock,
            "duration": duration,
            "path": cells,
        })
        self.next_move_id += 1

    def handle_jump(self, x, y):
        if self.game_over:
            return

        row = y // CELL_SIZE
        col = x // CELL_SIZE

        if not self.in_bounds(row, col):
            return

        cell = (row, col)

        if cell not in self.pieces:
            return

        if self.is_moving(cell):
            return

        self.jumps.append({
            "cell": cell,
            "piece": self.pieces[cell],
            "start": self.clock,
            "end": self.clock + JUMP_DURATION,
        })

    def wait(self, ms):
        self.clock += ms
        self.resolve_arrivals()
        self.jumps = [j for j in self.jumps if self.clock < j["end"]]

    def resolve_arrivals(self):
        arrived = [m for m in self.pending_moves if self.clock >= m["start"] + m["duration"]]
        arrived.sort(key=lambda m: m["id"])

        for move in arrived:
            if move not in self.pending_moves:
                continue

            arrival_time = move["start"] + move["duration"]

            for other in list(self.pending_moves):
                if other is move:
                    continue
                if other["id"] > move["id"] and set(other["path"]) & set(move["path"]):
                    self.pending_moves.remove(other)
                    if other["source"] in self.pieces:
                        del self.pieces[other["source"]]

            self.pending_moves.remove(move)
            if move["source"] in self.pieces:
                del self.pieces[move["source"]]

            airborne = self.active_jump_at(move["dest"], arrival_time)
            if airborne is not None and airborne["piece"][0] != move["piece"][0]:
                continue

            captured = self.pieces.get(move["dest"])
            if captured is not None and captured[1] == "K":
                self.game_over = True

            self.pieces[move["dest"]] = self.promote_if_needed(move["piece"], move["dest"])

    def promote_if_needed(self, token, dest):
        if token[1] != "P":
            return token
        color = token[0]
        last_row = 0 if color == "w" else self.num_rows - 1
        if dest[0] == last_row:
            return color + "Q"
        return token

    def render(self):
        return format_board(self.pieces, self.num_rows, self.num_cols)


def play(raw_text):
    """Run a full script (board + commands) and return the exact output text."""
    lines = raw_text.splitlines()
    board_lines, command_lines = split_sections(lines)

    try:
        grid = parse_board(board_lines)
    except ValueError as e:
        return str(e)

    state = GameState(grid)
    outputs = []

    for command in command_lines:
        tokens = command.split()
        cmd = tokens[0]
        if cmd == "click" and len(tokens) == 3:
            state.handle_click(int(tokens[1]), int(tokens[2]))
        elif cmd == "jump" and len(tokens) == 3:
            state.handle_jump(int(tokens[1]), int(tokens[2]))
        elif cmd == "wait" and len(tokens) == 2:
            state.wait(int(tokens[1]))
        elif cmd == "print" and len(tokens) == 2 and tokens[1] == "board":
            outputs.append(state.render())

    return "\n".join(outputs)


def main(stdin=sys.stdin, stdout=sys.stdout):
    result = play(stdin.read())
    if result:
        stdout.write(result + "\n")


if __name__ == "__main__":
    main()  # pragma: no cover
