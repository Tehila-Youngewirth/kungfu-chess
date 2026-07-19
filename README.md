# KungFu Chess Server — Business Logic (CTD, Part A)

A text-driven engine for a real-time chess variant. It reads a board and a list
of commands from standard input, simulates the game, and prints the resulting
board to standard output.

## How it works

- **Input**: a `Board:` section (rows of tokens) followed by a `Commands:`
  section (`click x y`, `jump x y`, `wait ms`, `print board`).
- **Tokens**: `.` is an empty cell; a piece is a colour (`w`/`b`) plus a type
  (`K` `Q` `R` `B` `N` `P`).
- **Output**: the exact board text produced by `print board`, or an error
  (`ERROR UNKNOWN_TOKEN`, `ERROR ROW_WIDTH_MISMATCH`) for an invalid board.

## Features

- Board parsing and validation
- Click-to-select and click-to-move with per-piece movement rules
- Blocking for sliding pieces (rook/bishop/queen), knights jump over blockers
- Pawns: single step, double step from the start row, diagonal capture,
  promotion to a queen on the last row
- Real-time movement (a move takes 1000 ms per cell) with a virtual clock
- Collisions between simultaneous moves (first requester wins)
- `jump` with air-capture of an arriving enemy
- Game over when a king is captured

## Run

```bash
python main.py < script.txt
```

## Tests

```bash
python -m coverage run -m pytest test_main.py
python -m coverage report -m
```

100% statement coverage, no monkey patching (the `main` I/O wrapper is tested
via dependency injection).
