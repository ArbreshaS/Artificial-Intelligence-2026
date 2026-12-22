"""
Grafikët e krahasimit dhe pozicioni fillestar.

Ekzekutimi:  python Detyra3/make_charts.py   (pas chess_minimax.py)
Rezultati:   Detyra3/results/position.png, nodes_vs_depth.png, time_vs_depth.png
"""

import json
import os

import chess
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
COLORS = {"MiniMax": "#257de0", "Alpha-Beta": "#f47230"}

with open(os.path.join(OUT, "results.json"), encoding="utf-8") as f:
    results = json.load(f)


def comparison_chart(key, label, file_name):
    """Një grafik për secilin skenar; boshti y në shkallë logaritmike."""
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), sharey=True)
    for ax, (scenario, data) in zip(axes, results.items()):
        for algorithm, color in COLORS.items():
            rows = [r for r in data["rows"] if r["algorithm"] == algorithm]
            depths = [r["depth"] for r in rows]
            values = [r[key] for r in rows]
            ax.plot(depths, values, color=color, lw=2, marker="o", label=algorithm)
            ax.annotate(f"{values[-1]:,.0f}", (depths[-1], values[-1]), xytext=(8, 0),
                        textcoords="offset points", va="center", fontsize=9)
        ax.set_yscale("log")
        ax.set_title(scenario, loc="left")
        ax.set_xlabel("Search Depth")
        ax.set_xticks(depths)
        ax.set_xlim(0.7, 4.7)
        ax.grid(axis="y", color="#e6e6e6")
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].set_ylabel(label + ", log scale")
    axes[0].legend(frameon=False)
    fig.suptitle(f"{label}: MiniMax vs Alpha-Beta", x=0.01, ha="left", fontweight="bold")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, file_name), dpi=150, facecolor="white")
    plt.close(fig)


def position_image():
    """Pozicioni fillestar në tabelë."""
    board = chess.Board(results["White to Move"]["fen"])
    fig, ax = plt.subplots(figsize=(4.5, 4.5))
    for square in chess.SQUARES:
        f, r = chess.square_file(square), chess.square_rank(square)
        ax.add_patch(plt.Rectangle((f, r), 1, 1, color="#f0d9b5" if (f + r) % 2 else "#b58863"))
        piece = board.piece_at(square)
        if piece:
            ax.text(f + 0.5, r + 0.47, piece.unicode_symbol(), ha="center", va="center", fontsize=32)
    for i in range(8):
        ax.text(i + 0.5, -0.3, "abcdefgh"[i], ha="center", va="center")
        ax.text(-0.3, i + 0.5, str(i + 1), ha="center", va="center")
    ax.set_xlim(-0.6, 8)
    ax.set_ylim(-0.6, 8)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "position.png"), dpi=150, facecolor="white")
    plt.close(fig)


position_image()
comparison_chart("nodes", "Nodes Explored", "nodes_vs_depth.png")
comparison_chart("time_ms", "Execution Time (ms)", "time_vs_depth.png")
print(f"Grafikët u ruajtën në {OUT}")
