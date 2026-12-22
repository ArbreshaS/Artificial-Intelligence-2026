"""
Detyra 3 – MiniMax dhe Alpha-Beta Pruning në shah.

Ekzekutimi:  python Detyra3/chess_minimax.py
Rezultati:   Detyra3/results/results.json  (dhe tabela në terminal)
"""

import json
import os
import sys
import time

import chess

# ---------------------------------------------------------------------------
# 1. Pozicioni fillestar (FEN) – dy skenarë
# ---------------------------------------------------------------------------
FEN = "8/5pk1/6p1/3q4/3P4/5Q2/5PK1/8 w - - 0 1"
SCENARIOS = {
    "White to Move": FEN,
    "Black to Move": FEN.replace(" w ", " b "),
}
DEPTHS = [1, 2, 3, 4]
ALGORITHMS = ["MiniMax", "Alpha-Beta"]
MATE = 100_000

# ---------------------------------------------------------------------------
# 2. Evaluation Function
#    Vlera është nga këndvështrimi i të Bardhit (pozitive = mirë për të Bardhin),
#    në centipawn (100 = një ushtar). Përbëhet nga katër elementet e kërkuara.
# ---------------------------------------------------------------------------

# 2.1 Vlera materiale e figurave
PIECE_VALUES = {chess.PAWN: 100, chess.KNIGHT: 320, chess.BISHOP: 330,
                chess.ROOK: 500, chess.QUEEN: 900, chess.KING: 0}

# 2.2 Pozicioni i figurave në tabelë (piece-square tables).
#     Tabelat janë për të Bardhin; rreshti i parë është rank 8.
PST = {
    chess.PAWN: [
        0, 0, 0, 0, 0, 0, 0, 0,
        50, 50, 50, 50, 50, 50, 50, 50,
        10, 10, 20, 30, 30, 20, 10, 10,
        5, 5, 10, 25, 25, 10, 5, 5,
        0, 0, 0, 20, 20, 0, 0, 0,
        5, -5, -10, 0, 0, -10, -5, 5,
        5, 10, 10, -20, -20, 10, 10, 5,
        0, 0, 0, 0, 0, 0, 0, 0],
    chess.KNIGHT: [
        -50, -40, -30, -30, -30, -30, -40, -50,
        -40, -20, 0, 0, 0, 0, -20, -40,
        -30, 0, 10, 15, 15, 10, 0, -30,
        -30, 5, 15, 20, 20, 15, 5, -30,
        -30, 0, 15, 20, 20, 15, 0, -30,
        -30, 5, 10, 15, 15, 10, 5, -30,
        -40, -20, 0, 5, 5, 0, -20, -40,
        -50, -40, -30, -30, -30, -30, -40, -50],
    chess.BISHOP: [
        -20, -10, -10, -10, -10, -10, -10, -20,
        -10, 0, 0, 0, 0, 0, 0, -10,
        -10, 0, 5, 10, 10, 5, 0, -10,
        -10, 5, 5, 10, 10, 5, 5, -10,
        -10, 0, 10, 10, 10, 10, 0, -10,
        -10, 10, 10, 10, 10, 10, 10, -10,
        -10, 5, 0, 0, 0, 0, 5, -10,
        -20, -10, -10, -10, -10, -10, -10, -20],
    chess.ROOK: [
        0, 0, 0, 0, 0, 0, 0, 0,
        5, 10, 10, 10, 10, 10, 10, 5,
        -5, 0, 0, 0, 0, 0, 0, -5,
        -5, 0, 0, 0, 0, 0, 0, -5,
        -5, 0, 0, 0, 0, 0, 0, -5,
        -5, 0, 0, 0, 0, 0, 0, -5,
        -5, 0, 0, 0, 0, 0, 0, -5,
        0, 0, 0, 5, 5, 0, 0, 0],
    chess.QUEEN: [
        -20, -10, -10, -5, -5, -10, -10, -20,
        -10, 0, 0, 0, 0, 0, 0, -10,
        -10, 0, 5, 5, 5, 5, 0, -10,
        -5, 0, 5, 5, 5, 5, 0, -5,
        0, 0, 5, 5, 5, 5, 0, -5,
        -10, 5, 5, 5, 5, 5, 0, -10,
        -10, 0, 5, 0, 0, 0, 0, -10,
        -20, -10, -10, -5, -5, -10, -10, -20],
    chess.KING: [  # endgame: mbreti aktiv drejt qendrës
        -50, -40, -30, -20, -20, -30, -40, -50,
        -30, -20, -10, 0, 0, -10, -20, -30,
        -30, -10, 20, 30, 30, 20, -10, -30,
        -30, -10, 30, 40, 40, 30, -10, -30,
        -30, -10, 30, 40, 40, 30, -10, -30,
        -30, -10, 20, 30, 30, 20, -10, -30,
        -30, -30, 0, 0, 0, 0, -30, -30,
        -50, -30, -30, -30, -30, -30, -30, -50],
}


def material(board):
    """2.1 Vlera materiale: shuma e vlerave të figurave të Bardhit minus të Ziut."""
    score = 0
    for piece in board.piece_map().values():
        value = PIECE_VALUES[piece.piece_type]
        score += value if piece.color == chess.WHITE else -value
    return score


def piece_position(board):
    """2.2 Pozicioni i figurave: bonus/penalizim nga piece-square tables."""
    score = 0
    for square, piece in board.piece_map().items():
        index = square ^ 56 if piece.color == chess.WHITE else square  # pasqyrim për të Ziun
        value = PST[piece.piece_type][index]
        score += value if piece.color == chess.WHITE else -value
    return score


def king_safety_of(board, color):
    """Ushtarët mbrojtës përpara mbretit (+15 secili) dhe fushat rreth mbretit
    të sulmuara nga kundërshtari (−10 secila)."""
    king = board.king(color)
    file, rank = chess.square_file(king), chess.square_rank(king)
    front = rank + (1 if color == chess.WHITE else -1)
    score = 0
    if 0 <= front <= 7:
        for f in (file - 1, file, file + 1):
            if 0 <= f <= 7 and board.piece_at(chess.square(f, front)) == chess.Piece(chess.PAWN, color):
                score += 15
    for square in board.attacks(king):
        if board.is_attacked_by(not color, square):
            score -= 10
    return score


def king_safety(board):
    """2.3 Siguria e mbretit: siguria e mbretit të Bardhë minus atij të Zi."""
    return king_safety_of(board, chess.WHITE) - king_safety_of(board, chess.BLACK)


PASSED_PAWN_BONUS = [0, 5, 10, 20, 35, 60, 100, 0]  # sipas rreshtit (nga këndvështrimi i lojtarit)


def positional_of(board, color):
    """Lëvizshmëria (2 pikë për çdo fushë që sulmojnë N, B, R, Q, pa fushat e zëna nga figurat
    e veta) dhe ushtarët e kaluar (passed pawns), që nuk kanë ushtar armik përpara."""
    score = 0
    own = board.occupied_co[color]
    for piece_type in (chess.KNIGHT, chess.BISHOP, chess.ROOK, chess.QUEEN):
        for square in board.pieces(piece_type, color):
            score += 2 * chess.popcount(int(board.attacks(square)) & ~own)
    enemy_pawns = board.pieces(chess.PAWN, not color)
    for square in board.pieces(chess.PAWN, color):
        file, rank = chess.square_file(square), chess.square_rank(square)
        blocked = any(abs(chess.square_file(e) - file) <= 1 and
                      (chess.square_rank(e) > rank if color == chess.WHITE else chess.square_rank(e) < rank)
                      for e in enemy_pawns)
        if not blocked:
            score += PASSED_PAWN_BONUS[rank if color == chess.WHITE else 7 - rank]
    return score


def positional_advantage(board):
    """2.4 Avantazhi pozicional: avantazhi i të Bardhit minus atij të Ziut."""
    return positional_of(board, chess.WHITE) - positional_of(board, chess.BLACK)


def evaluate(board):
    """Evaluation Function = materiali + pozicioni i figurave + siguria e mbretit + avantazhi pozicional."""
    return material(board) + piece_position(board) + king_safety(board) + positional_advantage(board)


# ---------------------------------------------------------------------------
# 3. Algoritmet: MiniMax dhe Alpha-Beta Pruning
#    I Bardhi maksimizon, i Ziu minimizon. Të dy kthejnë (vlera, principal variation).
# ---------------------------------------------------------------------------

def end_score(board, ply):
    """Vlera e një pozicioni pa lëvizje: mat (−/+ MATE, sa më shpejt aq më mirë) ose pat (0)."""
    if board.is_check():
        return -(MATE - ply) if board.turn == chess.WHITE else MATE - ply
    return 0


def minimax(board, depth, ply, counter):
    counter[0] += 1  # nyje e eksploruar
    moves = list(board.legal_moves)
    if not moves:
        return end_score(board, ply), []
    if depth == 0:
        return evaluate(board), []

    maximizing = board.turn == chess.WHITE
    best_score, best_line = (-float("inf"), []) if maximizing else (float("inf"), [])
    for move in moves:
        board.push(move)
        score, line = minimax(board, depth - 1, ply + 1, counter)
        board.pop()
        if (maximizing and score > best_score) or (not maximizing and score < best_score):
            best_score, best_line = score, [move] + line
    return best_score, best_line


def alphabeta(board, depth, ply, alpha, beta, counter):
    counter[0] += 1  # nyje e eksploruar
    moves = list(board.legal_moves)
    if not moves:
        return end_score(board, ply), []
    if depth == 0:
        return evaluate(board), []

    maximizing = board.turn == chess.WHITE
    best_score, best_line = (-float("inf"), []) if maximizing else (float("inf"), [])
    for move in moves:  # i njëjti rend lëvizjesh si te MiniMax
        board.push(move)
        score, line = alphabeta(board, depth - 1, ply + 1, alpha, beta, counter)
        board.pop()
        if maximizing:
            if score > best_score:
                best_score, best_line = score, [move] + line
            alpha = max(alpha, best_score)
        else:
            if score < best_score:
                best_score, best_line = score, [move] + line
            beta = min(beta, best_score)
        if alpha >= beta:
            break  # prerja: kundërshtari nuk do ta lejojë këtë degë
    return best_score, best_line


# ---------------------------------------------------------------------------
# 4. Analiza e performancës
# ---------------------------------------------------------------------------

def run(fen, depth, algorithm):
    """Kthen: Best Move, Nodes Explored, Execution Time, Principal Variation, Evaluation Score."""
    board = chess.Board(fen)
    counter = [0]
    start = time.perf_counter()
    if algorithm == "MiniMax":
        score, line = minimax(board, depth, 0, counter)
    else:
        score, line = alphabeta(board, depth, 0, -float("inf"), float("inf"), counter)
    elapsed_ms = (time.perf_counter() - start) * 1000
    return {
        "depth": depth,
        "algorithm": algorithm,
        "best_move": board.san(line[0]),
        "nodes": counter[0],
        "time_ms": round(elapsed_ms, 1),
        "pv": board.variation_san(line),
        "score": round(score / 100, 2),  # në njësi ushtari
    }


def main():
    if hasattr(sys.stdout, "reconfigure"):  # simbolet e shahut në Windows
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    results = {}
    for scenario, fen in SCENARIOS.items():
        board = chess.Board(fen)
        print(f"\n{scenario}   FEN: {fen}")
        print(board.unicode())
        print(f"Evaluation Score (statik): {evaluate(board) / 100:+.2f}\n")
        print(f"{'Depth':>5}  {'Algorithm':<10}  {'Nodes':>9}  {'Time (ms)':>10}  {'Best':<6}  {'Eval':>7}  PV")
        rows = []
        for depth in DEPTHS:
            for algorithm in ALGORITHMS:
                r = run(fen, depth, algorithm)
                rows.append(r)
                print(f"{r['depth']:>5}  {algorithm:<10}  {r['nodes']:>9,}  {r['time_ms']:>10,.1f}  "
                      f"{r['best_move']:<6}  {r['score']:>+7.2f}  {r['pv']}", flush=True)
            mm, ab = rows[-2], rows[-1]
            same = (mm["best_move"], mm["pv"], mm["score"]) == (ab["best_move"], ab["pv"], ab["score"])
            print(f"       -> Alpha-Beta: {100 * (1 - ab['nodes'] / mm['nodes']):.1f}% më pak nyje, "
                  f"i njëjti Best Move, PV dhe Evaluation Score: {'Po' if same else 'Jo'}")
        results[scenario] = {"fen": fen, "static_eval": round(evaluate(board) / 100, 2), "rows": rows}

    out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"\nRezultatet u ruajtën në {out_dir}{os.sep}results.json")


if __name__ == "__main__":
    main()
