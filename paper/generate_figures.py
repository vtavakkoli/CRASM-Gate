from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

OUT = Path(__file__).resolve().parent / "figures"
OUT.mkdir(parents=True, exist_ok=True)

SCENARIOS = [
    ("full framework", 0.993750, 19.578827),
    ("agentic interpreter", 0.993056, 0.082265),
    ("LLM only", 0.526389, 30.740129),
    ("ablation no rules", 0.493056, 18.749027),
    ("ablation no retrieval", 0.459028, 6.290413),
    ("semantic graph calibrated", 0.333333, 0.089223),
    ("RAG only", 0.326389, 0.079555),
    ("embedding similarity", 0.326389, 0.068271),
    ("ablation no LLM", 0.326389, 0.082273),
    ("rule based only", 0.312500, 0.040086),
]

DIFFICULTY = {
    "full framework": (0.981250, 1.000000, 1.000000),
    "agentic interpreter": (0.979167, 1.000000, 1.000000),
    "LLM only": (1.000000, 0.162500, 0.416667),
    "RAG only": (0.979167, 0.000000, 0.000000),
    "rule based only": (0.937500, 0.000000, 0.000000),
}


def _box(ax, xy, w, h, title, lines=(), fontsize=9):
    x, y = xy
    patch = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.02,rounding_size=0.02",
        linewidth=1.4,
        fill=False,
    )
    ax.add_patch(patch)
    ax.text(x + w / 2, y + h * 0.72, title, ha="center", va="center", weight="bold", fontsize=fontsize + 1)
    if lines:
        ax.text(x + w / 2, y + h * 0.38, "\n".join(lines), ha="center", va="center", fontsize=fontsize)
    return patch


def _arrow(ax, start, end, rad=0.0):
    ax.add_patch(
        FancyArrowPatch(
            start,
            end,
            arrowstyle="-|>",
            mutation_scale=14,
            linewidth=1.3,
            connectionstyle=f"arc3,rad={rad}",
        )
    )


def architecture():
    fig, ax = plt.subplots(figsize=(13, 5.6))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    ax.set_title("System Architecture of Agentic-ISynKGR", fontsize=17, weight="bold", pad=10)

    _box(ax, (0.02, 0.57), 0.15, 0.27, "Inputs", ["source path", "target standard", "candidate paths", "standard metadata"])
    _box(ax, (0.02, 0.15), 0.15, 0.27, "Standards", ["OPC UA / AAS", "IEEE 1451", "IEC 61499", "ISO15926-style"])
    _box(ax, (0.22, 0.35), 0.16, 0.34, "Task Builder", ["normalize labels", "split path segments", "preserve IDs", "output contract"])
    _box(ax, (0.43, 0.35), 0.16, 0.34, "Evidence Layer", ["semantic graph", "candidate fragments", "examples", "standard notes"])
    _box(ax, (0.64, 0.28), 0.17, 0.48, "Agentic Interpreter", ["interpret role/context", "rank hypotheses", "gated LLM if uncertain", "revise if needed"])
    _box(ax, (0.84, 0.35), 0.13, 0.34, "Validation", ["mapping rules", "path validator", "confidence gate", "error feedback"])

    _arrow(ax, (0.17, 0.57), (0.22, 0.52))
    _arrow(ax, (0.17, 0.30), (0.22, 0.48))
    _arrow(ax, (0.38, 0.52), (0.43, 0.52))
    _arrow(ax, (0.59, 0.52), (0.64, 0.52))
    _arrow(ax, (0.81, 0.52), (0.84, 0.52))
    _arrow(ax, (0.90, 0.35), (0.73, 0.28), rad=-0.35)
    ax.text(0.80, 0.14, "validation feedback triggers revision", ha="center", fontsize=9, style="italic")
    fig.tight_layout()
    fig.savefig(OUT / "system_architecture.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def agentic_loop():
    fig, ax = plt.subplots(figsize=(13, 4.8))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    ax.set_title("Agentic Semantic Interpretation", fontsize=17, weight="bold", pad=10)
    specs = [
        ("1 Parse", ["canonical", "mapping task"]),
        ("2 Retrieve", ["bounded semantic", "evidence"]),
        ("3 Interpret", ["semantic role", "target meaning"]),
        ("4 Validate", ["rules, constraints", "and paths"]),
        ("5 Finalize / Revise", ["select mapping", "or retry"]),
    ]
    xs = [0.03, 0.225, 0.42, 0.615, 0.81]
    w, h, y = 0.16, 0.42, 0.38
    for x, (title, lines) in zip(xs, specs):
        _box(ax, (x, y), w, h, title, lines, fontsize=10)
    for i in range(4):
        _arrow(ax, (xs[i] + w, y + h / 2), (xs[i + 1], y + h / 2))
    _arrow(ax, (xs[-1] + w / 2, y), (xs[1] + w / 2, y), rad=-0.35)
    ax.text(0.59, 0.10, "if invalid or insufficient evidence: revise and retry", ha="center", fontsize=10)
    fig.tight_layout()
    fig.savefig(OUT / "agentic_loop.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def scenario_f1():
    labels = [x[0] for x in SCENARIOS][::-1]
    scores = [x[1] for x in SCENARIOS][::-1]
    fig, ax = plt.subplots(figsize=(9.2, 5.4))
    bars = ax.barh(labels, scores)
    ax.set_xlim(0, 1.04)
    ax.set_xlabel("F1")
    ax.set_title("Aggregate F1 by Configuration")
    ax.grid(axis="x", alpha=0.25)
    for bar, value in zip(bars, scores):
        ax.text(value + 0.008, bar.get_y() + bar.get_height() / 2, f"{value:.3f}", va="center", fontsize=8)
    fig.tight_layout()
    fig.savefig(OUT / "scenario_f1_ieee.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def difficulty():
    labels = list(DIFFICULTY)
    x = list(range(len(labels)))
    width = 0.24
    fig, ax = plt.subplots(figsize=(9.2, 4.8))
    for offset, idx, name in [(-width, 0, "easy"), (0, 1, "medium"), (width, 2, "hard")]:
        ax.bar([v + offset for v in x], [DIFFICULTY[k][idx] for k in labels], width=width, label=name)
    ax.set_ylim(0, 1.05)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=15, ha="right")
    ax.set_ylabel("accuracy")
    ax.set_title("Accuracy by Difficulty")
    ax.legend(ncol=3)
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(OUT / "difficulty_ieee.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def quality_latency():
    fig, ax = plt.subplots(figsize=(7.2, 4.8))
    for name, f1, latency in SCENARIOS:
        ax.scatter(latency, f1, s=42)
        if name in {"full framework", "agentic interpreter", "LLM only", "rule based only"}:
            ax.annotate(name, (latency, f1), xytext=(4, 4), textcoords="offset points", fontsize=8)
    ax.set_xscale("symlog", linthresh=0.05)
    ax.set_ylim(0.25, 1.04)
    ax.set_xlabel("mean latency per sample (s, symlog)")
    ax.set_ylabel("F1")
    ax.set_title("Quality-Latency Trade-off")
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(OUT / "quality_latency_ieee.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def main():
    architecture()
    agentic_loop()
    scenario_f1()
    difficulty()
    quality_latency()
    print(f"Generated paper figures under {OUT}")


if __name__ == "__main__":
    main()
