"""Charts for the report, drawn only from the CSV files in experiment/results/.

Run after run_experiment.py:  .venv\\Scripts\\python experiment\\draw_charts.py
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

OUT = Path(__file__).parent / "results"
FIG = OUT / "figures"
INK, INK2, GRID, OURS, OTHER, PAST = "#1f2328", "#59636e", "#e4e7eb", "#257de0", "#8c959f", "#d1542a"
plt.rcParams.update({"font.family": "Segoe UI", "font.size": 9.5, "text.color": INK, "axes.labelcolor": INK2, "xtick.color": INK2,
                     "ytick.color": INK2, "axes.edgecolor": "#c4cad1", "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True})
OUR, FORM, BOTH = "Our hybrid", "Merit formula (no AI)", "Merit formula + context seats (no AI)"


def save(fig, name):
    FIG.mkdir(exist_ok=True)
    fig.savefig(FIG / f"{name}.png", dpi=300, facecolor="white", bbox_inches="tight", pad_inches=0.06)
    plt.close(fig)


def tradeoff():
    m = pd.read_csv(OUT / "models.csv").groupby("model")[["agree_past", "acc_true", "min_ratio"]].mean()
    fig, axes = plt.subplots(1, 2, figsize=(6.7, 3.3), sharey=True)
    names = {"Symbolic rules": "Rules", "Neural network": "Neural net", "Genetic algorithm": "GA", "Ensemble": "Ensemble",
             FORM: "Merit formula", BOTH: "Formula +\ncontext seats", OUR: "Our hybrid"}
    place = PLACES
    for k, (ax, col, title) in enumerate(zip(axes, ("agree_past", "acc_true"), ("Agrees with past decisions", "Finds truly qualified applicants"))):
        ax.axhline(0.8, color=INK2, lw=1.1, ls=(0, (4, 3)), zorder=2)
        for n, short in names.items():
            x, y = m.loc[n, col] * 100, m.loc[n, "min_ratio"]
            ax.scatter(x, y, s=62, color=OURS if n == OUR else OTHER, edgecolor="white", lw=1.2, zorder=4)
            dx, dy, ha = place[k][n]
            ax.annotate(short, (x, y), (dx, dy), textcoords="offset points", ha=ha, va="center", fontsize=8.8, color=INK,
                        fontweight="semibold" if n == OUR else "normal", linespacing=1.0)
        ax.set_title(title, fontsize=10.5, loc="left", color=INK, fontweight="semibold")
        ax.set_xlabel("% of applicants decided the same way" if k == 0 else "% of applicants decided correctly")
        ax.set_ylim(0.3, 1.0)
        ax.set_xlim((78, 95) if k == 0 else (80.5, 95))
        ax.set_xticks([80, 85, 90, 95])
    axes[0].set_ylabel("Lowest group ratio (higher is fairer)")
    axes[0].text(94.9, 0.79, "0.80 warning line", fontsize=8.4, color=INK2, va="top", ha="right", style="italic")
    fig.tight_layout(w_pad=1.6)
    save(fig, "fig_tradeoff_v2")


R, L = (8, 0, "left"), (-8, 0, "right")
PLACES = [{"Symbolic rules": L, "Neural network": L, "Genetic algorithm": (8, 7, "left"), "Ensemble": (8, -6, "left"), FORM: L, BOTH: (0, 19, "center"), OUR: R},
          {"Symbolic rules": R, "Neural network": L, "Genetic algorithm": (-7, 8, "right"), "Ensemble": R, FORM: L, BOTH: (0, 19, "center"), OUR: R}]


def seats():
    s = pd.read_csv(OUT / "sweep.csv")
    s = s[s["share"].notna()].groupby("share")[["min_ratio", "acc_true"]]
    m, sd = s.mean(), s.std()
    fig, axes = plt.subplots(1, 2, figsize=(6.7, 2.55))
    for ax, col, k, title in ((axes[0], "min_ratio", 1, "Lowest group ratio"), (axes[1], "acc_true", 100, "Truly correct decisions, %")):
        x = m.index * 100
        ax.fill_between(x, (m[col] - sd[col]) * k, (m[col] + sd[col]) * k, color=OURS, alpha=0.14, lw=0)
        ax.plot(x, m[col] * k, color=OURS, lw=2, marker="o", ms=6, mec="white", mew=1)
        for a, b in zip(x, m[col] * k):
            ax.annotate(f"{b:.2f}" if k == 1 else f"{b:.1f}", (a, b), (0, 9), textcoords="offset points", ha="center", fontsize=8.6)
        ax.set_title(title, fontsize=10.5, loc="left", fontweight="semibold")
        ax.set_xlabel("Context seats, % of all seats")
        ax.set_xticks(x)
    axes[0].axhline(0.8, color=INK2, lw=1.1, ls=(0, (4, 3)))
    axes[0].text(20.6, 0.79, "0.80", fontsize=8.4, color=INK2, va="top", ha="right", style="italic")
    axes[0].set_ylim(0.6, 1.0)
    axes[1].set_ylim(86, 94)
    fig.tight_layout(w_pad=2)
    save(fig, "fig_seats")


def robustness():
    r = pd.read_csv(OUT / "robust.csv").groupby(["kind", "level", "model"])["acc_true"].mean() * 100
    fig, axes = plt.subplots(1, 2, figsize=(6.7, 2.9), sharey=True)
    short = {"Symbolic rules": "Rules", "Neural network": "Neural net", "Genetic algorithm": "GA", "Ensemble": "Ensemble", OUR: "Our hybrid"}
    styles = {"Symbolic rules": "-", "Neural network": (0, (1, 1.2)), "Genetic algorithm": (0, (6, 2)), "Ensemble": "-", OUR: "-"}
    for ax, kind, title, unit in ((axes[0], "missing", "Extra missing values", "% of values removed"), (axes[1], "noise", "Extra random error", "size of error (standard deviations)")):
        ends = []
        for n, t in short.items():
            y = pd.concat([r["clean"].xs(n, level="model"), r[kind].xs(n, level="model")])
            x = y.index * (100 if kind == "missing" else 1)
            c = OURS if n == OUR else PAST if n == "Ensemble" else OTHER
            ax.plot(x, y, color=c, lw=2.2 if n in (OUR, "Ensemble") else 1.6, ls=styles[n], zorder=4 if n == OUR else 3)
            ends.append([y.iloc[-1], t, x[-1]])
        ends.sort()
        for i in range(1, len(ends)):                   # keep end labels at least 1.25 points apart
            ends[i][0] = max(ends[i][0], ends[i - 1][0] + 1.25)
        for y, t, x in ends:
            ax.text(x * 1.03, y, t, fontsize=8.8, va="center", fontweight="semibold" if t == "Our hybrid" else "normal")
        ax.set_xlim(0, x * 1.36)
        ax.set_xticks([0, 10, 20, 30, 40] if kind == "missing" else [0, 0.25, 0.5, 0.75, 1.0])
        ax.set_title(title, fontsize=10.5, loc="left", fontweight="semibold")
        ax.set_xlabel(unit)
    axes[0].set_ylabel("Truly correct decisions, %")
    fig.tight_layout(w_pad=1.5)
    save(fig, "fig_robust_v2")


if __name__ == "__main__":
    tradeoff(), seats(), robustness()
    print("charts written to", FIG)
