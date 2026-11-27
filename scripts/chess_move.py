"""Update the interactive graphical SVG chess board in README.md from a GitHub Issue (`chess: e2e4` or `chess: new`)."""

import os
import re
from pathlib import Path
import chess
import chess.svg

FEN_PATH = Path("chess_state.fen")
BOARD_SVG = Path("assets/chess-board.svg")
README_PATH = Path("README.md")

# High-contrast deep-ocean slate palette (both white AND black pieces stay crisp & readable)
COLORS = {
    "square light": "#cbd5e1",
    "square dark": "#475569",
    "square light lastmove": "#7dd3fc",
    "square dark lastmove": "#0284c7",
    "margin": "#0d1117",
    "coord": "#94a3b8",
}

POPULAR_OPENINGS = [
    "e2e4", "d2d4", "c2c4", "g1f3", "b1c3", "f1c4", "f1b5", "e1g1",
    "e7e5", "c7c5", "d7d5", "g8f6", "e7e6", "c7c6", "b8c6", "f8c5", "e8g8",
]


def pick_quick_moves(board: chess.Board, limit: int = 8) -> list[str]:
    legal = list(board.legal_moves)
    legal_uci = {m.uci(): m for m in legal}
    picked: list[str] = []

    # 1. Popular book/opening moves first
    for uci in POPULAR_OPENINGS:
        if uci in legal_uci and uci not in picked:
            picked.append(uci)
        if len(picked) >= limit:
            return picked

    # 2. Captures & checks next
    for m in legal:
        u = m.uci()
        if u not in picked and (board.is_capture(m) or board.gives_check(m)):
            picked.append(u)
        if len(picked) >= limit:
            return picked

    # 3. Remaining legal moves
    for m in legal:
        u = m.uci()
        if u not in picked:
            picked.append(u)
        if len(picked) >= limit:
            return picked

    return picked


def render_block(board: chess.Board, repo: str, last_move_uci: str = "", last_player: str = "") -> str:
    turn = "White" if board.turn == chess.WHITE else "Black"
    sample_moves = pick_quick_moves(board, limit=8)
    move_links = " · ".join(
        f"[`{m}`](https://github.com/{repo}/issues/new?title=chess%3A+{m}&body=Just+click+Submit+to+play+{m}!)"
        for m in sample_moves
    )
    custom_move = f"[Play Any Move](https://github.com/{repo}/issues/new?title=chess%3A+e2e4&body=Replace+e2e4+in+the+title+with+any+legal+UCI+move+and+click+Submit!)"
    new_game = f"[Start New Game](https://github.com/{repo}/issues/new?title=chess%3A+new&body=Reset+board)"

    parts = [f"**Turn:** {turn}"]
    if last_move_uci:
        who = f" by `@{last_player}`" if last_player else ""
        parts.append(f"**Last move:** `{last_move_uci}`{who}")
    status = " · ".join(parts)
    if board.is_game_over():
        status = f"**Game Over** ({board.result()}) — {new_game}"

    return "\n".join([
        '<p align="center"><img src="./assets/chess-board.svg" width="380" alt="Interactive Chess Board"/></p>',
        "",
        f'<p align="center">{status}</p>',
        "",
        f'<p align="center"><b>Quick moves:</b> {move_links}</p>',
        f'<p align="center">{custom_move} · {new_game}</p>',
    ])


def main() -> None:
    repo = os.environ.get("REPO", "guillelaggu/guillelaggu")
    title = os.environ.get("ISSUE_TITLE", "").strip()
    player = os.environ.get("ISSUE_USER", "").strip()
    board = chess.Board(FEN_PATH.read_text().strip()) if FEN_PATH.exists() else chess.Board()
    last_move_obj = None
    last_move_uci = ""

    if title.lower().startswith("chess:"):
        cmd = title.split(":", 1)[1].strip()
        if cmd.lower() == "new":
            board = chess.Board()
            last_move_uci = "new game"
        else:
            try:
                move = chess.Move.from_uci(cmd)
                if move in board.legal_moves:
                    board.push(move)
                    last_move_obj = move
                    last_move_uci = cmd
            except ValueError:
                pass

    BOARD_SVG.parent.mkdir(parents=True, exist_ok=True)
    BOARD_SVG.write_text(chess.svg.board(board, lastmove=last_move_obj, size=380, colors=COLORS))
    FEN_PATH.write_text(board.fen() + "\n")

    if README_PATH.exists():
        block = f"<!-- CHESS_START -->\n{render_block(board, repo, last_move_uci, player)}\n<!-- CHESS_END -->"
        readme = README_PATH.read_text()
        updated = re.sub(r"<!-- CHESS_START -->.*?<!-- CHESS_END -->", block, readme, flags=re.S)
        README_PATH.write_text(updated)


if __name__ == "__main__":
    main()
