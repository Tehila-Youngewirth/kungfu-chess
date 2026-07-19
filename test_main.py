"""Unit tests for the KungFu Chess server logic (main.py).

Each test feeds a small script (board + commands) to ``play`` and checks the
exact text output, the same way the VPL grader does. Lower-level helper
functions and the ``main`` I/O wrapper are tested directly too, so every line
of ``main.py`` is exercised (100% coverage) without any monkey patching.
"""

import io

import main


def run(script):
    """Helper: strip the leading newline so tests can use triple-quoted text."""
    return main.play(script.strip("\n"))


# ---------------------------------------------------------------------------
# Board parsing and validation
# ---------------------------------------------------------------------------

def test_parse_and_print_rectangular_board():
    script = """
Board:
wK . . bK
. . . .
wR . . bR
Commands:
print board
"""
    assert run(script) == "wK . . bK\n. . . .\nwR . . bR"


def test_reject_unknown_token():
    script = """
Board:
wK xZ
. .
Commands:
print board
"""
    assert run(script) == "ERROR UNKNOWN_TOKEN"


def test_reject_row_width_mismatch():
    script = """
Board:
wK . .
. bK
Commands:
print board
"""
    assert run(script) == "ERROR ROW_WIDTH_MISMATCH"


def test_is_valid_token_variants():
    assert main.is_valid_token(".") is True
    assert main.is_valid_token("wK") is True
    assert main.is_valid_token("bQ") is True
    assert main.is_valid_token("xZ") is False
    assert main.is_valid_token("w") is False
    assert main.is_valid_token("www") is False


# ---------------------------------------------------------------------------
# Selection and clicking
# ---------------------------------------------------------------------------

def test_click_moves_piece():
    script = """
Board:
wK . .
. . .
. . .
Commands:
click 50 50
click 150 150
wait 1000
print board
"""
    assert run(script) == ". . .\n. wK .\n. . ."


def test_click_empty_cell_does_not_select():
    script = """
Board:
wK . .
. . .
. . .
Commands:
click 150 150
click 250 250
wait 1000
print board
"""
    assert run(script) == "wK . .\n. . .\n. . ."


def test_click_outside_board_is_ignored():
    script = """
Board:
wK . .
. . .
. . .
Commands:
click 350 50
click -10 50
print board
"""
    assert run(script) == "wK . .\n. . .\n. . ."


def test_clicking_friendly_piece_replaces_selection():
    script = """
Board:
wR . wK
. . .
Commands:
click 50 50
click 250 50
click 250 150
wait 1000
print board
"""
    assert run(script) == "wR . .\n. . wK"


# ---------------------------------------------------------------------------
# Piece movement shapes
# ---------------------------------------------------------------------------

def test_king_one_step_valid_two_steps_invalid():
    valid = """
Board:
wK . .
. . .
. . .
Commands:
click 50 50
click 150 150
wait 1000
print board
"""
    invalid = """
Board:
wK . .
. . .
. . .
Commands:
click 50 50
click 250 250
wait 1000
print board
"""
    assert run(valid) == ". . .\n. wK .\n. . ."
    assert run(invalid) == "wK . .\n. . .\n. . ."


def test_rook_straight_valid_diagonal_invalid():
    straight = """
Board:
wR . .
Commands:
click 50 50
click 250 50
wait 2000
print board
"""
    diagonal = """
Board:
wR . .
. . .
. . .
Commands:
click 50 50
click 150 150
wait 1000
print board
"""
    assert run(straight) == ". . wR"
    assert run(diagonal) == "wR . .\n. . .\n. . ."


def test_bishop_and_queen_and_knight():
    bishop = """
Board:
wB . .
. . .
. . .
Commands:
click 50 50
click 250 250
wait 2000
print board
"""
    knight = """
Board:
wN . .
. . .
. . .
Commands:
click 50 50
click 150 250
wait 3000
print board
"""
    queen = """
Board:
wQ . .
. . .
. . .
Commands:
click 50 50
click 250 250
wait 2000
print board
"""
    assert run(bishop) == ". . .\n. . .\n. . wB"
    assert run(knight) == ". . .\n. . .\n. wN ."
    assert run(queen) == ". . .\n. . .\n. . wQ"


# ---------------------------------------------------------------------------
# Blocking and capture
# ---------------------------------------------------------------------------

def test_rook_blocked_by_own_piece():
    script = """
Board:
wR wP .
Commands:
click 50 50
click 250 50
wait 2000
print board
"""
    assert run(script) == "wR wP ."


def test_knight_jumps_over_blockers():
    script = """
Board:
wN wP .
wP . .
. . .
Commands:
click 50 50
click 150 250
wait 3000
print board
"""
    assert run(script) == ". wP .\nwP . .\n. wN ."


def test_rook_captures_enemy_at_destination():
    script = """
Board:
wR . bR
Commands:
click 50 50
click 250 50
wait 2000
print board
"""
    assert run(script) == ". . wR"


# ---------------------------------------------------------------------------
# Pawns
# ---------------------------------------------------------------------------

def test_pawn_single_step_and_no_forward_capture():
    single = """
Board:
. . .
. . .
. wP .
. . .
Commands:
click 150 250
click 150 150
wait 1000
print board
"""
    blocked = """
Board:
. . .
. bR .
. wP .
. . .
Commands:
click 150 250
click 150 150
wait 1000
print board
"""
    assert run(single) == ". . .\n. wP .\n. . .\n. . ."
    assert run(blocked) == ". . .\n. bR .\n. wP .\n. . ."


def test_pawn_diagonal_capture():
    script = """
Board:
. . .
bR . .
. wP .
. . .
Commands:
click 150 250
click 50 150
wait 1000
print board
"""
    assert run(script) == ". . .\nwP . .\n. . .\n. . ."


def test_pawn_double_from_start_valid():
    white = """
Board:
. . .
. . .
. . .
. wP .
. . .
Commands:
click 150 350
click 150 150
wait 2000
print board
"""
    black = """
Board:
. . .
. bP .
. . .
. . .
. . .
Commands:
click 150 150
click 150 350
wait 2000
print board
"""
    assert run(white) == ". . .\n. wP .\n. . .\n. . .\n. . ."
    assert run(black) == ". . .\n. . .\n. . .\n. bP .\n. . ."


def test_pawn_double_from_non_start_invalid():
    script = """
Board:
. . .
. . .
. . .
. wP .
Commands:
click 150 350
click 150 150
wait 2000
print board
"""
    assert run(script) == ". . .\n. . .\n. . .\n. wP ."


def test_pawn_double_blocked_invalid():
    script = """
Board:
. . .
. bR .
. wP .
. . .
Commands:
click 150 250
click 150 50
wait 2000
print board
"""
    assert run(script) == ". . .\n. bR .\n. wP .\n. . ."


def test_pawn_promotes_to_queen():
    white = """
Board:
. . .
. wP .
Commands:
click 150 150
click 150 50
wait 1000
print board
"""
    black = """
Board:
. bP .
. . .
Commands:
click 150 50
click 150 150
wait 1000
print board
"""
    assert run(white) == ". wQ .\n. . ."
    assert run(black) == ". . .\n. bQ ."


def test_promoted_queen_moves_diagonal():
    script = """
Board:
. . .
. wP .
. . .
Commands:
click 150 150
click 150 50
wait 1000
click 150 50
click 250 150
wait 1000
print board
"""
    assert run(script) == ". . .\n. . wQ\n. . ."


# ---------------------------------------------------------------------------
# Real-time movement, collisions, redirects
# ---------------------------------------------------------------------------

def test_move_takes_time_before_arrival():
    script = """
Board:
wR . .
Commands:
click 50 50
click 150 50
wait 500
print board
"""
    assert run(script) == "wR . ."


def test_two_cell_move_before_and_after_arrival():
    script = """
Board:
wR . .
Commands:
click 50 50
click 250 50
wait 1000
print board
wait 1000
print board
"""
    assert run(script) == "wR . .\n. . wR"


def test_moving_piece_ignores_redirect():
    script = """
Board:
wR . .
Commands:
click 50 50
click 250 50
wait 1000
click 50 50
click 150 50
wait 1000
print board
"""
    assert run(script) == ". . wR"


def test_enemy_collision_first_requester_wins():
    white_first = """
Board:
wR . . bR
Commands:
click 50 50
click 350 50
click 350 50
click 50 50
wait 3000
print board
"""
    black_first = """
Board:
wR . . bR
Commands:
click 350 50
click 50 50
click 50 50
click 350 50
wait 3000
print board
"""
    assert run(white_first) == ". . . wR"
    assert run(black_first) == "bR . . ."


# ---------------------------------------------------------------------------
# Game over
# ---------------------------------------------------------------------------

def test_king_capture_ends_game_and_blocks_moves():
    script = """
Board:
wR . bK
bR . .
Commands:
click 50 50
click 250 50
wait 2000
click 50 150
click 150 150
wait 1000
print board
"""
    assert run(script) == ". . wR\nbR . ."


# ---------------------------------------------------------------------------
# Jump + air capture
# ---------------------------------------------------------------------------

def test_jump_lands_same_square():
    script = """
Board:
. . .
. wK .
. . .
Commands:
jump 150 150
wait 1000
print board
"""
    assert run(script) == ". . .\n. wK .\n. . ."


def test_airborne_piece_captures_arriving_enemy():
    script = """
Board:
. . .
wK bR .
. . .
Commands:
jump 50 150
click 150 150
click 50 150
wait 1000
print board
"""
    assert run(script) == ". . .\nwK . .\n. . ."


def test_jump_too_late_does_not_save_piece():
    script = """
Board:
. . .
wK bR .
. . .
Commands:
click 150 150
click 50 150
wait 1000
jump 50 150
print board
"""
    assert run(script) == ". . .\nbR . .\n. . ."


def test_enemy_arrives_after_landing_captures_normally():
    script = """
Board:
. . . .
wK . . bR
. . . .
Commands:
jump 50 150
wait 1000
click 350 150
click 50 150
wait 3000
print board
"""
    assert run(script) == ". . . .\nbR . . .\n. . . ."


def test_cannot_jump_while_moving():
    script = """
Board:
wR . .
Commands:
click 50 50
click 250 50
wait 500
jump 50 50
wait 1500
print board
"""
    assert run(script) == ". . wR"


def test_airborne_capture_only_enemy():
    script = """
Board:
. . .
wK wR .
. . .
Commands:
jump 50 150
click 150 150
click 50 150
wait 1000
print board
"""
    assert run(script) == ". . .\nwK wR .\n. . ."


def test_jump_outside_board_and_empty_cell_are_ignored():
    outside = """
Board:
wK .
Commands:
jump 350 50
print board
"""
    empty = """
Board:
wK .
Commands:
jump 150 50
print board
"""
    assert run(outside) == "wK ."
    assert run(empty) == "wK ."


def test_no_action_after_game_over_click_and_jump():
    script = """
Board:
wR bK .
. wP .
Commands:
click 50 50
click 150 50
wait 1000
click 150 150
click 150 50
jump 150 150
print board
"""
    # White rook captures the black king -> game over; later click/jump ignored.
    assert run(script) == ". wR .\n. wP ."


# ---------------------------------------------------------------------------
# Small pure helpers
# ---------------------------------------------------------------------------

def test_helper_functions():
    assert main.same_color("wK", "wP") is True
    assert main.same_color("wK", "bP") is False
    assert main.pawn_forward("w") == -1
    assert main.pawn_forward("b") == 1
    assert main.pawn_start_row("w", 8) == 6
    assert main.pawn_start_row("b", 8) == 1
    assert main.needs_clear_path("R", 0, 3) is True
    assert main.needs_clear_path("P", 2, 0) is True
    assert main.needs_clear_path("N", 1, 2) is False
    assert main.path_cells("N", (0, 0), (1, 2)) == [(0, 0), (1, 2)]
    assert main.path_cells("R", (0, 0), (0, 2)) == [(0, 0), (0, 1), (0, 2)]


def test_zero_distance_move_is_illegal():
    assert main.is_legal_shape("wK", (0, 0), (0, 0), 3, False) is False


def test_unknown_piece_letter_has_no_legal_shape():
    # Defensive default: a piece type with no movement rule cannot move.
    assert main.is_legal_shape("wZ", (0, 0), (0, 1), 3, False) is False


def test_split_sections_skips_blank_lines():
    lines = ["Board:", "", "wK .", "", "Commands:", "", "print board"]
    board_lines, command_lines = main.split_sections(lines)
    assert board_lines == ["wK ."]
    assert command_lines == ["print board"]


def test_empty_script_produces_no_output():
    assert main.play("") == ""


# ---------------------------------------------------------------------------
# main() I/O wrapper (dependency injection, no monkey patching)
# ---------------------------------------------------------------------------

def test_main_reads_stdin_and_writes_stdout():
    script = "Board:\nwK .\nCommands:\nprint board\n"
    stdin = io.StringIO(script)
    stdout = io.StringIO()
    main.main(stdin=stdin, stdout=stdout)
    assert stdout.getvalue() == "wK .\n"


def test_main_writes_nothing_when_no_output():
    stdin = io.StringIO("Board:\nwK .\nCommands:\n")
    stdout = io.StringIO()
    main.main(stdin=stdin, stdout=stdout)
    assert stdout.getvalue() == ""
