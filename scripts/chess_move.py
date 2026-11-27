"""Update the interactive graphical SVG chess board in README.md from a GitHub Issue (`chess: e2e4` or `chess: new`)."""

import os
import re
from pathlib import Path
import chess
import chess.svg

FEN_PATH = Path("chess_state.fen")
BOARD_SVG = Path("assets/chess-board.svg")
README_PATH = Path("README.md")

COLORS = {
    "square light": "#1e293b",
    "square dark": "#0f172a",
    "square light lastmove": "#0284c7",
    "square dark lastmove": "#0369a1",
    "margin": "#0d1117",
    "coord": "#94a3b8",
}

def render_block(board: chess.Board, repo: str, last_move_uci: str = "") -> str:
    turn = "White" if board.turn == chess.WHITE else "Black"
    sample_moves = [m.uci() for m in list(board.legal_moves)[:10]]
    move_links = " · ".join(
        f"[`{m}`](https://github.com/{repo}/issues/new?title=chess%3A+{m}&body=Just+click+Submit+to+play+{m}!)"
        for m in sample_moves
    )
    new_game = f"[Start New Game](https://github.com/{repo}/issues/new?title=chess%3A+new&body=Reset+board)"
    status = f"**Turn:** {turn}" + (f" · **Last move:** `{last_move_uci}`" if last_move_uci else "")
    if board.is_game_over():
        status = f"**Game Over** ({board.result()}) — {new_game}"

    return "\n".join([
        f'<p align="center"><img src="./assets/chess-board.svg" width="360" alt="Interactive Chess Board"/></p>',
        "",
        f'<p align="center">{status}</p>',
        "",
        f"**Quick moves:** {move_links} · {new_game}",
    ])

def main() -> None:
    repo = os.environ.get("REPO", "guillelaggu/guillelaggu")
    title = os.environ.get("ISSUE_TITLE", "").strip()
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
    BOARD_SVG.write_text(chess.svg.board(board, lastmove=last_move_obj, size=360, colors=COLORS))
    FEN_PATH.write_text(board.fen() + "\n")

    block = f"<!-- CHESS_START -->\n{render_block(board, repo, last_move_uci)}\n<!-- CHESS_END -->"
    readme = README_PATH.read_text()
    updated = re.sub(r"<!-- CHESS_START -->.*?<!-- CHESS_END -->", block, readme, flags=re.S)
    README_PATH.write_text(updated)

if __name__ == "__main__":
    main()
