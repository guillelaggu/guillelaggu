"""Update the animated vector SVG chess board in README.md from a GitHub Issue (`chess: e2e4` or `chess: new`).

- Renders a sleek aurora-dark animated SVG replay (`assets/chess-board.svg`) using python-chess's official
  Staunton vector piece paths (`xlink:href` + `href` for full browser & renderer compatibility).
- Live final frame defaults to opacity: 1 so static renderers always display the live position cleanly.
- Uses pure HTML pill buttons (zero raw Markdown inside HTML tags -> zero broken links!).
"""

import os
import re
from pathlib import Path
import chess
import chess.svg

MOVES_PATH = Path("chess_moves.txt")
BOARD_SVG = Path("assets/chess-board.svg")
README_PATH = Path("README.md")

# Classic Italian Game opening so visitors immediately see a lively animated replay & can play Black's move!
DEFAULT_SEED_MOVES = ["e2e4", "e7e5", "g1f3"]

_PIECE_IDS = {
    (chess.PAWN, chess.WHITE): "white-pawn",
    (chess.KNIGHT, chess.WHITE): "white-knight",
    (chess.BISHOP, chess.WHITE): "white-bishop",
    (chess.ROOK, chess.WHITE): "white-rook",
    (chess.QUEEN, chess.WHITE): "white-queen",
    (chess.KING, chess.WHITE): "white-king",
    (chess.PAWN, chess.BLACK): "black-pawn",
    (chess.KNIGHT, chess.BLACK): "black-knight",
    (chess.BISHOP, chess.BLACK): "black-bishop",
    (chess.ROOK, chess.BLACK): "black-rook",
    (chess.QUEEN, chess.BLACK): "black-queen",
    (chess.KING, chess.BLACK): "black-king",
}


def extract_piece_defs() -> str:
    full = chess.svg.board(chess.Board())
    m = re.search(r"<defs>(.*?)</defs>", full, flags=re.S)
    return m.group(1) if m else ""


def build_animated_board_svg(uci_moves: list[str], last_player: str = "") -> str:
    """Build a crisp aurora-dark animated SVG showing the last up to 6 plies leading to the live position."""
    board = chess.Board()
    san_history: list[str] = []
    boards_seq: list[tuple[chess.Board, chess.Move | None, str]] = [(board.copy(), None, "Start")]

    for uci in uci_moves:
        move = chess.Move.from_uci(uci)
        if move in board.legal_moves:
            san = board.san(move)
            board.push(move)
            san_history.append(san)
            boards_seq.append((board.copy(), move, san))

    frames = boards_seq[-6:]
    n_frames = len(frames)
    piece_defs = extract_piece_defs()

    W, H = 420, 468
    bx, by = 34, 62
    sq = 44
    board_px = sq * 8

    css_lines = []
    if n_frames == 1:
        css_lines.append(".frame-0 { opacity: 1; }")
    else:
        # Hold live final position longest (3.5x), replay earlier moves cleanly (1x each)
        weights = [1.0] * (n_frames - 1) + [3.5]
        total_w = sum(weights)
        dur = max(5.5, total_w * 1.15)
        cum = 0.0
        for i, w in enumerate(weights):
            p_start = (cum / total_w) * 100.0
            p_end = ((cum + w) / total_w) * 100.0
            cum += w
            eps = 0.2
            if i == 0:
                kf = (
                    f"@keyframes f{i} {{"
                    f"0%, {p_end - eps:.2f}% {{ opacity: 1; }}"
                    f"{p_end:.2f}%, 100% {{ opacity: 0; }}"
                    f"}}"
                )
                css_lines.append(kf)
                css_lines.append(f".frame-{i} {{ opacity: 0; animation: f{i} {dur:.1f}s infinite; }}")
            elif i == n_frames - 1:
                kf = (
                    f"@keyframes f{i} {{"
                    f"0%, {p_start - eps:.2f}% {{ opacity: 0; }}"
                    f"{p_start:.2f}%, 99.8% {{ opacity: 1; }}"
                    f"100% {{ opacity: 0; }}"
                    f"}}"
                )
                css_lines.append(kf)
                # Default opacity: 1 so static SVG renderers ALWAYS display the live board!
                css_lines.append(f".frame-{i} {{ opacity: 1; animation: f{i} {dur:.1f}s infinite; }}")
            else:
                kf = (
                    f"@keyframes f{i} {{"
                    f"0%, {p_start - eps:.2f}% {{ opacity: 0; }}"
                    f"{p_start:.2f}%, {p_end - eps:.2f}% {{ opacity: 1; }}"
                    f"{p_end:.2f}%, 100% {{ opacity: 0; }}"
                    f"}}"
                )
                css_lines.append(kf)
                css_lines.append(f".frame-{i} {{ opacity: 0; animation: f{i} {dur:.1f}s infinite; }}")

    squares_svg = []
    for rank in range(8):
        for file_idx in range(8):
            is_light = (rank + file_idx) % 2 == 0
            fill = "#cbd5e1" if is_light else "#3f586e"
            x = bx + file_idx * sq
            y = by + rank * sq
            squares_svg.append(f'    <rect x="{x}" y="{y}" width="{sq}" height="{sq}" fill="{fill}"/>')

    coords_svg = []
    for i, ch in enumerate("abcdefgh"):
        cx = bx + i * sq + sq / 2
        coords_svg.append(
            f'    <text x="{cx:.1f}" y="{by + board_px + 18}" text-anchor="middle" '
            f'font-family="ui-monospace,monospace" font-size="11" font-weight="700" fill="#5eead4">{ch}</text>'
        )
    for i in range(8):
        cy = by + i * sq + sq / 2 + 4
        coords_svg.append(
            f'    <text x="{bx - 13}" y="{cy:.1f}" text-anchor="middle" '
            f'font-family="ui-monospace,monospace" font-size="11" font-weight="700" fill="#5eead4">{8 - i}</text>'
        )

    frames_svg = []
    for idx, (b_state, last_mv, san_lbl) in enumerate(frames):
        els = []
        if last_mv is not None:
            for sq_i in (last_mv.from_square, last_mv.to_square):
                f_i = chess.square_file(sq_i)
                r_i = 7 - chess.square_rank(sq_i)
                x = bx + f_i * sq
                y = by + r_i * sq
                hl = "#38bdf8" if sq_i == last_mv.to_square else "#0ea5e9"
                els.append(f'      <rect x="{x}" y="{y}" width="{sq}" height="{sq}" fill="{hl}" fill-opacity="0.48"/>')
        for sq_i, piece in b_state.piece_map().items():
            f_i = chess.square_file(sq_i)
            r_i = 7 - chess.square_rank(sq_i)
            x = bx + f_i * sq
            y = by + r_i * sq
            pid = _PIECE_IDS[(piece.piece_type, piece.color)]
            sc = sq / 45.0
            els.append(f'      <use xlink:href="#{pid}" href="#{pid}" transform="translate({x},{y}) scale({sc:.4f})"/>')
        badge_txt = f"LIVE · {san_lbl}" if idx == n_frames - 1 else f"REPLAY · {san_lbl}"
        els.append(
            f'      <text x="{W - 22}" y="38" text-anchor="end" font-family="ui-monospace,monospace" '
            f'font-size="11" font-weight="700" fill="#5eead4">{badge_txt}</text>'
        )
        frames_svg.append(f'  <g class="frame-{idx}">\n' + "\n".join(els) + "\n  </g>")

    live_board = frames[-1][0]
    turn_str = "White to move" if live_board.turn == chess.WHITE else "Black to move"
    if live_board.is_game_over():
        turn_str = f"Game Over ({live_board.result()})"
    recent_pgn = " ".join(san_history[-6:]) if san_history else "Starting position"
    footer_note = f"Moves: {recent_pgn}" + (f" · @{last_player}" if last_player else "")

    return f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Interactive Community Chess Board">
  <defs>
    <linearGradient id="chessBg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#05131e"/>
      <stop offset="100%" stop-color="#09212e"/>
    </linearGradient>
{piece_defs}
  </defs>
  <style>
{chr(10).join("    " + ln for ln in css_lines)}
  </style>

  <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="16" fill="url(#chessBg)" stroke="#164e63" stroke-width="1.5"/>

  <!-- Header -->
  <circle cx="24" cy="34" r="4.5" fill="#2dd4bf"/>
  <text x="36" y="38" font-family="-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif" font-size="14" font-weight="700" fill="#f0fdfa">Community Chess · {turn_str}</text>

  <!-- Board Frame -->
  <rect x="{bx - 2}" y="{by - 2}" width="{board_px + 4}" height="{board_px + 4}" rx="4" fill="#0f2937" stroke="#2dd4bf" stroke-opacity="0.45" stroke-width="1.5"/>
  <g>
{chr(10).join(squares_svg)}
  </g>
  <g>
{chr(10).join(coords_svg)}
  </g>

  <!-- Animated Replay Frames -->
{chr(10).join(frames_svg)}

  <!-- Footer Move History -->
  <text x="{W / 2:.0f}" y="{H - 14}" text-anchor="middle" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="11" fill="#94a3b8">{footer_note}</text>
</svg>
"""


def suggest_default_move(board: chess.Board) -> str:
    preferred = ["b8c6", "g8f6", "d7d6", "f1c4", "e2e4", "d2d4", "e7e5", "c7c5"]
    legal = {m.uci() for m in board.legal_moves}
    for u in preferred:
        if u in legal:
            return u
    return next(iter(legal), "new")


def render_block(board: chess.Board, repo: str, last_move_uci: str = "", last_player: str = "") -> str:
    turn = "White" if board.turn == chess.WHITE else "Black"
    sample = suggest_default_move(board)
    play_url = (
        f"https://github.com/{repo}/issues/new?"
        f"title=chess%3A+{sample}&"
        f"body=Replace+{sample}+in+the+title+with+any+legal+UCI+move+(e.g.+b8c6,+g8f6,+e2e4)+and+click+Submit!"
    )
    reset_url = f"https://github.com/{repo}/issues/new?title=chess%3A+new&body=Click+Submit+to+start+a+fresh+game!"

    status_html = f"<b>{turn} to move</b>"
    if last_move_uci:
        who = f" by <code>@{last_player}</code>" if last_player else ""
        status_html += f" · Last move: <code>{last_move_uci}</code>{who}"
    if board.is_game_over():
        status_html = f"<b>Game Over ({board.result()})</b>"

    return "\n".join([
        '<p align="center">',
        '  <img src="./assets/chess-board.svg" width="400" alt="Interactive Community Chess Board"/>',
        "</p>",
        f'<p align="center">{status_html}</p>',
        '<p align="center">',
        f'  <a href="{play_url}"><img src="https://img.shields.io/badge/Play_Next_Move-14b8a6?style=for-the-badge&logo=lichess&logoColor=white" alt="Play Next Move"/></a>',
        f'  <a href="{reset_url}"><img src="https://img.shields.io/badge/New_Game-334155?style=for-the-badge&logo=github&logoColor=white" alt="New Game"/></a>',
        "</p>",
    ])


def main() -> None:
    repo = os.environ.get("REPO", "guillelaggu/guillelaggu")
    title = os.environ.get("ISSUE_TITLE", "").strip()
    player = os.environ.get("ISSUE_USER", "").strip()

    if MOVES_PATH.exists():
        uci_moves = [m.strip() for m in MOVES_PATH.read_text().splitlines() if m.strip()]
    else:
        uci_moves = list(DEFAULT_SEED_MOVES)

    board = chess.Board()
    valid_moves: list[str] = []
    for u in uci_moves:
        try:
            mv = chess.Move.from_uci(u)
            if mv in board.legal_moves:
                board.push(mv)
                valid_moves.append(u)
        except ValueError:
            pass

    last_move_uci = valid_moves[-1] if valid_moves else ""

    if title.lower().startswith("chess:"):
        cmd = title.split(":", 1)[1].strip()
        if cmd.lower() == "new":
            board = chess.Board()
            valid_moves = []
            last_move_uci = "new game"
        else:
            try:
                move = chess.Move.from_uci(cmd)
                if move in board.legal_moves:
                    board.push(move)
                    valid_moves.append(cmd)
                    last_move_uci = cmd
            except ValueError:
                pass

    BOARD_SVG.parent.mkdir(parents=True, exist_ok=True)
    BOARD_SVG.write_text(build_animated_board_svg(valid_moves, player))
    MOVES_PATH.write_text("\n".join(valid_moves) + ("\n" if valid_moves else ""))

    if README_PATH.exists():
        block = f"<!-- CHESS_START -->\n{render_block(board, repo, last_move_uci, player)}\n<!-- CHESS_END -->"
        readme = README_PATH.read_text()
        updated = re.sub(r"<!-- CHESS_START -->.*?<!-- CHESS_END -->", block, readme, flags=re.S)
        README_PATH.write_text(updated)


if __name__ == "__main__":
    main()
