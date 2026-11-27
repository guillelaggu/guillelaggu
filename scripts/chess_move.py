"""Update the interactive chess board in README.md from a GitHub Issue title (`chess: e2e4` or `chess: new`)."""

import os
import re
from pathlib import Path
import chess

FEN_PATH = Path("chess_state.fen")
README_PATH = Path("README.md")

PIECES = {
    "P": "♙", "N": "♘", "B": "♗", "R": "♖", "Q": "♕", "K": "♔",
    "p": "♟", "n": "♞", "b": "♝", "r": "♜", "q": "♛", "k": "♚",
}

def render_board(board: chess.Board, repo: str, last_move: str = "") -> str:
    turn = "White" if board.turn == chess.WHITE else "Black"
    rows = ["| | a | b | c | d | e | f | g | h |", "| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |"]
    for rank in range(7, -1, -1):
        cells = [f"**{rank + 1}**"]
        for file in range(8):
            piece = board.piece_at(chess.square(file, rank))
            cells.append(PIECES[piece.symbol()] if piece else "·")
        rows.append("| " + " | ".join(cells) + " |")

    sample_moves = [m.uci() for m in list(board.legal_moves)[:8]]
    move_links = " · ".join(
        f"[`{m}`](https://github.com/{repo}/issues/new?title=chess%3A+{m}&body=Just+click+Submit+to+play+{m}!)"
        for m in sample_moves
    )
    new_game = f"[Start New Game](https://github.com/{repo}/issues/new?title=chess%3A+new&body=Reset+board)"
    status = f"**Turn:** {turn}" + (f" · **Last move:** `{last_move}`" if last_move else "")
    if board.is_game_over():
        status = f"**Game Over** ({board.result()}) — {new_game}"

    return "\n".join([
        status,
        "",
        *rows,
        "",
        f"**Quick moves:** {move_links} · {new_game}",
    ])

def main() -> None:
    repo = os.environ.get("REPO", "guillelaggu/guillelaggu")
    title = os.environ.get("ISSUE_TITLE", "").strip()
    board = chess.Board(FEN_PATH.read_text().strip()) if FEN_PATH.exists() else chess.Board()
    last_move = ""

    if title.lower().startswith("chess:"):
        cmd = title.split(":", 1)[1].strip()
        if cmd.lower() == "new":
            board = chess.Board()
            last_move = "new game"
        else:
            try:
                move = chess.Move.from_uci(cmd)
                if move in board.legal_moves:
                    board.push(move)
                    last_move = cmd
            except ValueError:
                pass

    FEN_PATH.write_text(board.fen() + "\n")
    block = f"<!-- CHESS_START -->\n{render_board(board, repo, last_move)}\n<!-- CHESS_END -->"
    readme = README_PATH.read_text()
    updated = re.sub(r"<!-- CHESS_START -->.*?<!-- CHESS_END -->", block, readme, flags=re.S)
    README_PATH.write_text(updated)

if __name__ == "__main__":
    main()
