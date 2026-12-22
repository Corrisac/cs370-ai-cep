"""CEP Phase 3: system architecture and applicant-journey diagrams.

Run:  .venv\\Scripts\\python diagrams\\draw_diagrams.py
Writes PNG (300 dpi) and SVG files next to this script.

Colour code
  grey   = applicant data and preprocessing
  blue   = AI models
  green  = responsible-AI safeguards (privacy, fairness, explainability)
  orange = people and accountability
Numbered badges match the six items of the brief's Part C.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Polygon

HERE = Path(__file__).parent
FONT = "Segoe UI"
ICON_FONT = "Segoe Fluent Icons"
INK, INK2 = "#1f2328", "#59636e"

THEME = {  # fill, border, header text, badge
    "data":  ("#f3f4f6", "#8c959f", "#3b434b", "#6e7781"),
    "model": ("#eaf2fd", "#257de0", "#174f94", "#257de0"),
    "safe":  ("#e7f6f1", "#00a383", "#00684f", "#00a383"),
    "human": ("#fdf0e8", "#f47230", "#a4430f", "#f47230"),
}
ICON = {"doc": "", "filter": "", "robot": "", "bulb": "", "people": "",
        "mail": "", "lock": "", "shield": "", "chart": "", "gavel": "",
        "person": "", "refresh": ""}

plt.rcParams.update({"font.family": FONT, "text.color": INK, "svg.fonttype": "none"})


# ---------------------------------------------------------------- drawing helpers
def canvas(w, h, scale=0.1):
    fig = plt.figure(figsize=(w * scale, h * scale))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.set_aspect("equal")
    ax.axis("off")
    return fig, ax


def box(ax, x, y, w, h, kind, lw=1.4, r=1.1, fill=None, edge=None, z=2, dashed=False):
    fc, ec, _, _ = THEME[kind]
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}",
                                fc=fill or fc, ec=edge or ec, lw=lw, zorder=z,
                                ls=(0, (4, 2)) if dashed else "-"))


def badge(ax, x, y, n, kind, r=1.25):
    ax.add_patch(Circle((x, y), r, fc=THEME[kind][3], ec="white", lw=1.2, zorder=6))
    ax.text(x, y - 0.05, str(n), ha="center", va="center", fontsize=8.5, color="white",
            fontweight="bold", zorder=7)


def header(ax, x, y, text, kind, icon=None, n=None, size=10.5):
    """Badge, icon and bold title on one line starting at x."""
    cx = x
    if n is not None:
        badge(ax, cx + 1.25, y, n, kind)
        cx += 3.2
    if icon:
        ax.text(cx, y, ICON[icon], fontfamily=ICON_FONT, fontsize=size + 0.5, color=THEME[kind][2],
                ha="left", va="center", zorder=7)
        cx += 2.6
    ax.text(cx, y, text, fontsize=size, fontweight="semibold", color=THEME[kind][2],
            ha="left", va="center", zorder=7)


def bullets(ax, x, y, items, step=2.55, size=8.3, color=INK2):
    yy = y
    for i, t in enumerate(items):
        cont = t.startswith("  ")
        if i:
            yy -= step * (0.78 if cont else 1.0)
        ax.text(x + (1.25 if cont else 0), yy, t.strip() if cont else "•  " + t, fontsize=size,
                color=color, ha="left", va="center", zorder=7)


def chip(ax, x, y, w, h, text, kind, size=8, strong=False):
    fc, ec, tc, _ = THEME[kind]
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.8",
                                fc="white", ec=ec, lw=1.6 if strong else 0.9, zorder=4))
    ax.text(x + w / 2, y + h / 2, text, fontsize=size, color=tc if strong else INK, ha="center",
            va="center", zorder=5, linespacing=1.15, fontweight="semibold" if strong else "normal")


def arrow(ax, p1, p2, color=INK2, lw=1.5, rad=0.0, dashed=False, z=5, head=8):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle=f"-|>,head_length={head / 20},head_width={head / 34}",
                                 connectionstyle=f"arc3,rad={rad}", color=color, lw=lw, zorder=z,
                                 shrinkA=0, shrinkB=0, ls=(0, (4, 2.5)) if dashed else "-",
                                 mutation_scale=10))


def path(ax, pts, color=INK2, lw=1.5, dashed=False, z=5):
    """Elbow connector through the given points, arrow head on the last segment."""
    xs, ys = zip(*pts[:-1])
    ax.plot(xs, ys, color=color, lw=lw, zorder=z, solid_capstyle="round",
            ls=(0, (4, 2.5)) if dashed else "-")
    arrow(ax, pts[-2], pts[-1], color=color, lw=lw, dashed=dashed, z=z)


def label(ax, x, y, text, size=7.6, color=INK2, ha="center", bg=True, style="italic"):
    ax.text(x, y, text, fontsize=size, color=color, ha=ha, va="center", zorder=8, style=style,
            bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="none") if bg else None)


def legend(ax, x, y):
    items = [("data", "Data & preprocessing"), ("model", "AI models"),
             ("safe", "Responsible-AI safeguards"), ("human", "People & accountability")]
    for kind, text in items:
        fc, ec, _, _ = THEME[kind]
        ax.add_patch(FancyBboxPatch((x, y - 0.9), 2.6, 1.8, boxstyle="round,pad=0,rounding_size=0.5",
                                    fc=fc, ec=ec, lw=1.2, zorder=4))
        ax.text(x + 3.4, y, text, fontsize=8, color=INK2, va="center")
        x += 7.0 + len(text) * 0.62


def save(fig, name):
    for ext in ("png", "svg"):
        fig.savefig(HERE / f"{name}.{ext}", dpi=300, facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------- 1. architecture
def mini(ax, x, y, w, h, title, sub, kind="model", dashed=False, ts=10, ss=8.8):
    """White box with a bold title and one or two lines under it."""
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.8", fc="white", ec=THEME[kind][1],
                                lw=1.2, zorder=4, ls=(0, (3, 2)) if dashed else "-"))
    ax.text(x + w / 2, y + h - 1.75, title, fontsize=ts, fontweight="semibold", color=THEME[kind][2], ha="center", va="center", zorder=5)
    ax.text(x + w / 2, y + (h - 2.6) / 2, sub, fontsize=ss, color=INK2, ha="center", va="center", zorder=5, linespacing=1.15)


def head(ax, x, y, text, kind, n, size=12):
    badge(ax, x + 1.2, y, n, kind, r=1.35)
    ax.text(x + 3.3, y, text, fontsize=size, fontweight="semibold", color=THEME[kind][2], va="center", zorder=6)


def lines(ax, x, y, items, step=2.3, size=9.4):
    for i, t in enumerate(items):
        ax.text(x, y - i * step, t, fontsize=size, color=INK2 if not t.startswith("*") else INK, va="center", zorder=5,
                fontweight="semibold" if t.startswith("*") else "normal") if not t.startswith("*") else \
            ax.text(x, y - i * step, t[1:], fontsize=size, color=INK, va="center", zorder=5, fontweight="semibold")


def architecture():
    W, H = 100, 66
    fig, ax = canvas(W, H, scale=0.115)
    x = 1.5
    for kind, text in (("data", "Applicant data"), ("model", "Automatic steps"), ("safe", "Safeguards"), ("human", "People")):
        fc, ec, _, _ = THEME[kind]
        ax.add_patch(FancyBboxPatch((x, 63.5), 2.6, 1.7, boxstyle="round,pad=0,rounding_size=0.5", fc=fc, ec=ec, lw=1.2, zorder=4))
        ax.text(x + 3.3, 64.35, text, fontsize=9.4, color=INK2, va="center")
        x += 6.5 + len(text) * 0.95
    ax.text(98.5, 64.35, "Numbers = Part C items 1–6", fontsize=9.4, color=INK2, ha="right", va="center")

    # 5 privacy
    box(ax, 1.5, 53.5, 97, 8.7, "safe", r=1.4)
    head(ax, 2.6, 60, "Privacy and data protection", "safe", 5)
    cx, cw = 3, 18.0
    for t in ("Consent + AI-use notice", "Only the fields we need", "Encrypted everywhere", "Access by role, logged", "Deleted after a set time"):
        chip(ax, cx, 54.4, cw, 3.5, t, "safe", size=9.4)
        cx += cw + 1.0

    # 1 intake and cleaning
    box(ax, 1.5, 29, 19, 22, "data")
    head(ax, 2.4, 48.6, "Intake + cleaning", "data", 1, 11.5)
    lines(ax, 3, 45, ["Online form, marks,", "test score, documents", "", "Merge duplicates", "Fix wrong scales", "Blank impossible values", "Flag what is missing"], 2.2)

    # 2 decision support
    box(ax, 24, 29, 38, 22, "model", lw=1.8)
    head(ax, 25, 48.6, "AI decision support", "model", 2)
    for i, (t, u) in enumerate((("Rules", "60% minimum,\nforward chaining"), ("Score", "logistic\nregression"), ("Open seats", "filled from the\ntop score down"))):
        mini(ax, 25.3 + i * 12.3, 39.4, 10.8, 7.2, t, u)
        if i < 2:
            arrow(ax, (25.3 + i * 12.3 + 11, 43), (25.3 + (i + 1) * 12.3 - 0.2, 43), color=THEME["model"][1], lw=1.4)
    mini(ax, 25.3, 30.3, 17.5, 6.9, "Set once a year", "proxy check, then GA picks\nthe fields and seat share", dashed=True)
    mini(ax, 44.2, 30.3, 16.5, 6.9, "Context seats", "at most 15%, low-income\nor rural applicants")
    arrow(ax, (41.5, 37.3), (41.5, 39.2), color=THEME["model"][1], lw=1.4)
    arrow(ax, (55.3, 39.2), (55.3, 37.4), color=THEME["model"][1], lw=1.4)

    # 6 people
    box(ax, 66, 29, 18, 22, "human", lw=1.8)
    head(ax, 66.9, 48.6, "Human review", "human", 6, 11.5)
    lines(ax, 67.4, 45, ["*Full review:", "flagged cases, context", "seats, 10% sample", "*Quick check:", "every other refusal", "*Sign-off: clear admits"], 2.25)
    ax.text(75, 30.7, "Can override, reason logged", fontsize=8.8, color=THEME["human"][2], ha="center", va="center", fontweight="semibold")
    box(ax, 87, 29, 11.5, 22, "human")
    ax.text(92.75, 46.8, "Final\ndecision", fontsize=11.5, fontweight="semibold", color=THEME["human"][2], ha="center", va="center", linespacing=1.1)
    ax.text(92.75, 37.3, "Signed by a\nnamed member\n\nLetter with\nreasons and\nappeal route", fontsize=9.4, color=INK2, ha="center", va="center", linespacing=1.2)
    for p, q in ((20.5, 24), (62, 66), (84, 87)):
        arrow(ax, (p + 0.2, 43), (q - 0.2, 43), color=INK, lw=1.9, head=10)

    # sensitive vault: the only place that holds the sensitive fields
    box(ax, 1.5, 13.8, 19, 12.3, "safe", lw=2.0)
    ax.text(11, 24.2, "Sensitive vault", fontsize=11, fontweight="semibold", color=THEME["safe"][2], ha="center", va="center")
    lines(ax, 2.6, 21.8, ["Gives out only:", "· groups, to the monitor", "· income, for need awards", "· yes/no, context seats"], 2.1, 9.0)
    g = THEME["safe"][1]
    arrow(ax, (11, 28.8), (11, 26.3), color=g, lw=1.6)
    arrow(ax, (11, 13.6), (11, 11.3), color=g, lw=1.6, dashed=True)
    arrow(ax, (20.7, 17), (23.8, 17), color=g, lw=1.6, dashed=True)
    path(ax, [(20.7, 23), (22.2, 23), (22.2, 27.6), (48.5, 27.6), (48.5, 30.1)], color=g, lw=1.6, dashed=True)

    # scholarships
    box(ax, 24, 13.8, 17.5, 12.3, "model")
    ax.text(32.75, 24.2, "Scholarship service", fontsize=11, fontweight="semibold", color=THEME["model"][2], ha="center", va="center")
    lines(ax, 25.2, 21.6, ["Only for those admitted", "Need fund: half", "Merit fund: half", "Signed by people too"], 2.1, 9.4)
    arrow(ax, (32.75, 28.8), (32.75, 26.3), color=THEME["model"][1], lw=1.5)

    # 4 explainability
    box(ax, 44.5, 13.8, 17.5, 12.3, "safe")
    head(ax, 45, 24.2, "Explanations", "safe", 4, 11)
    lines(ax, 45.7, 21.3, ["Points for each field", "What would change it", "Which rule was not met", "Public model card"], 2.1, 9.4)
    arrow(ax, (58.5, 28.8), (58.5, 26.3), color=g, lw=1.5)
    path(ax, [(62.2, 20), (64, 20), (64, 34), (65.8, 34)], color=g, lw=1.5)

    # appeals
    box(ax, 66, 13.8, 32.5, 12.3, "human")
    ax.text(68, 24.2, "Appeals", fontsize=11, fontweight="semibold", color=THEME["human"][2], va="center")
    lines(ax, 68, 21.3, ["Within 14 days, free of charge", "A different reviewer re-checks the whole file", "Result goes back to the fairness monitor"], 2.4)
    arrow(ax, (92.75, 28.8), (92.75, 26.3), color=THEME["human"][1], lw=1.5)
    arrow(ax, (75, 26.3), (75, 28.8), color=THEME["human"][1], lw=1.5)

    # 3 fairness
    box(ax, 1.5, 1.2, 97, 9.9, "safe", r=1.4)
    head(ax, 2.6, 8.9, "Fairness and bias monitor", "safe", 3)
    ax.text(97, 8.9, "Owned by the ethics board", fontsize=9.4, color=THEME["safe"][2], ha="right", va="center", style="italic")
    cx, cw = 3, 22.75
    for t in ("Admit rates by income,\nregion, gender, disability", "Warning if any group\nratio falls below 0.80", "Warning blocks a new model\nuntil the board reviews it", "Yearly outside audit,\nsummary made public"):
        chip(ax, cx, 2.1, cw, 4.6, t, "safe", size=9.4)
        cx += cw + 1.0
    path(ax, [(43, 28.8), (43, 20), (43, 11.3)], color=g, lw=1.5, z=3)
    arrow(ax, (82.25, 13.6), (82.25, 11.3), color=THEME["human"][1], lw=1.5)
    save(fig, "architecture")


# ---------------------------------------------------------------- 2. one applicant's journey
def step(ax, x, yc, w, kind, n, title, sub, h=9.0):
    y = yc - h / 2
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=1.0",
                                fc="white", ec=THEME[kind][1], lw=1.5, zorder=4))
    badge(ax, x + 1.7, y + h - 1.9, n, kind, r=1.05)
    ax.text(x + 3.2, y + h - 1.9, title, fontsize=9.6, fontweight="semibold", color=THEME[kind][2],
            va="center", zorder=5)
    ax.text(x + w / 2, y + 3.0, sub, fontsize=8.6, color=INK2, ha="center", va="center", zorder=5,
            linespacing=1.15)


def tag(ax, xc, y, text):
    w = len(text) * 0.6 + 1.6
    ax.add_patch(FancyBboxPatch((xc - w / 2, y - 0.85), w, 1.7, boxstyle="round,pad=0,rounding_size=0.85",
                                fc=THEME["safe"][1], ec="white", lw=1.0, zorder=6))
    ax.text(xc, y, text, fontsize=7.8, color="white", ha="center", va="center", zorder=7,
            fontweight="semibold")


def journey():
    W, H = 100, 51
    fig, ax = canvas(W, H, scale=0.115)
    lanes = [("human", "Applicant", "person", 36.5, 50), ("model", "AI system", "robot", 21.5, 35),
             ("human", "Admission\ncommittee", "people", 6.5, 20)]
    for kind, name, icon, y0, y1 in lanes:
        fc, ec, tc, _ = THEME[kind]
        ax.add_patch(FancyBboxPatch((1, y0), 98, y1 - y0, boxstyle="round,pad=0,rounding_size=1.2",
                                    fc=fc, ec="none", alpha=0.55, zorder=1))
        ax.add_patch(FancyBboxPatch((1, y0), 11, y1 - y0, boxstyle="round,pad=0,rounding_size=1.2",
                                    fc=fc, ec=ec, lw=1.3, zorder=2))
        ym = (y0 + y1) / 2
        ax.text(6.5, ym + 2.6, ICON[icon], fontfamily=ICON_FONT, fontsize=13, color=tc, ha="center",
                va="center", zorder=3)
        ax.text(6.5, ym - 1.6, name, fontsize=10, fontweight="semibold", color=tc, ha="center",
                va="center", zorder=3, linespacing=1.1)
    ya, yi, yc = 43.25, 28.25, 13.25

    step(ax, 13.2, ya, 12, "human", 1, "Applies", "reads the AI notice,\ngives consent")
    step(ax, 25.5, yi, 12, "model", 2, "Checks data", "errors fixed, gaps\nflagged, no penalty")
    step(ax, 39.5, yi, 12, "model", 3, "Rules + score", "recommendation\nwith its reasons")
    # decision diamond
    cx, hw, hh = 58, 5.0, 4.6
    ax.add_patch(Polygon([(cx - hw, yi), (cx, yi + hh), (cx + hw, yi), (cx, yi - hh)], closed=True,
                         fc=THEME["model"][1], ec="white", lw=1.5, zorder=4))
    ax.text(cx, yi, "Flagged?", fontsize=9.2, color="white", fontweight="semibold", ha="center",
            va="center", zorder=5)
    ax.text(62.3, yi + 4.4, "Missing or odd data,\nnear the cut-off, a context\nseat, or in the 10% sample",
            fontsize=8.2, color=INK2, va="center", style="italic", linespacing=1.15)
    step(ax, 39.5, yc, 12, "human", 4, "Quick check", "every refusal looked\nat; admits signed off")
    step(ax, 60.3, yc, 12.4, "human", 4, "Full review", "whole file and reasons;\nmay disagree")
    step(ax, 75, yc, 12, "human", 5, "Decision", "a named member signs;\noverrides are logged")
    step(ax, 75, yi, 12, "model", 6, "Scholarship", "need and merit funds,\nif admitted; signed too")
    step(ax, 75, ya, 12, "human", 7, "Letter", "decision, reasons,\nhow to appeal")
    step(ax, 88.3, ya, 10.2, "human", 8, "Appeal", "within 14\ndays, free")
    step(ax, 88.3, yc, 10.2, "human", 9, "Re-check", "by a different\nmember")

    c = INK2
    path(ax, [(19.2, ya - 4.5), (19.2, yi), (25.5, yi)], color=c)
    arrow(ax, (37.5, yi), (39.5, yi), color=c)
    arrow(ax, (51.5, yi), (cx - hw, yi), color=c)
    path(ax, [(cx + hw, yi), (66.5, yi), (66.5, yc + 4.5)], color=c)
    label(ax, 64.7, yi - 1.8, "Yes", size=7.6, style="normal")
    path(ax, [(cx, yi - hh), (cx, 20.9), (45, 20.9), (45, yc + 4.5)], color=c)
    label(ax, 51.5, 20.9, "No", size=7.6, style="normal")
    arrow(ax, (72.7, yc), (75, yc), color=c)
    path(ax, [(45, yc - 4.5), (45, 7.6), (81, 7.6), (81, yc - 4.5)], color=c)
    arrow(ax, (81, yc + 4.5), (81, yi - 4.5), color=c)
    arrow(ax, (81, yi + 4.5), (81, ya - 4.5), color=c)
    arrow(ax, (87, ya), (88.3, ya), color=c)
    arrow(ax, (93.5, ya - 4.5), (93.5, yc + 4.5), color=c)
    arrow(ax, (88.3, yc), (87, yc), color=c)

    for xc, y, t in ((19.2, ya + 4.5, "Transparency"), (31.5, yi + 4.5, "Inclusiveness"),
                     (45.5, yi + 4.5, "Explainability"), (66.5, yc + 4.5, "Human oversight"),
                     (81, ya + 4.5, "Transparency"), (93.4, ya + 4.5, "Accountability"),
                     (81, yc + 4.5, "Accountability")):
        tag(ax, xc, y, t)

    # audit strip
    ax.add_patch(FancyBboxPatch((1, 0.8), 98, 4.2, boxstyle="round,pad=0,rounding_size=1.0",
                                fc="white", ec=THEME["human"][1], lw=1.2, zorder=2))
    ax.text(2.8, 2.9, ICON["gavel"], fontfamily=ICON_FONT, fontsize=10, color=THEME["human"][2],
            va="center", zorder=3)
    ax.text(5.6, 2.9, "Audit log:", fontsize=9.6, fontweight="semibold",
            color=THEME["human"][2], va="center", zorder=3)
    ax.text(14.5, 2.9, "data used  ·  model version  ·  score and reasons  ·  who reviewed  ·  override reason  ·  appeal outcome", fontsize=9.2, color=INK2, va="center", zorder=3)
    save(fig, "applicant_journey")


# ---------------------------------------------------------------- 3. forward chaining on one real test case
def chaining():
    import json
    ex = json.loads((HERE.parent / "experiment" / "results" / "worked_examples.json").read_text(encoding="utf8"))["need_award"]
    v = ex["values"]
    fig, ax = canvas(100, 40, scale=0.065)
    facts = [("MatricMet", f"matric {v['matric_pct']:.1f}% ≥ 60%", 32.5), ("HsscMet", f"HSSC {v['hssc_pct']:.1f}% ≥ 60%", 26.3), ("RankWithinSeats", "score is high enough", 19.0),
             ("IncomeVerified", "family income proved", 11.7), ("IncomeBelowLimit", f"Rs {v['monthly_income_k']:.0f}k ≤ Rs 60k", 5.5), ("RankWithinNeedAwards", "within the award budget", -0.7)]
    for t, u, y in facts:
        ax.add_patch(FancyBboxPatch((1, y), 25.5, 5.2, boxstyle="round,pad=0,rounding_size=1", fc=THEME["data"][0], ec=THEME["data"][1], lw=1))
        ax.text(13.75, y + (3.5 if u else 2.6), t, fontsize=8, fontweight="semibold", color=INK, ha="center", va="center")
        if u:
            ax.text(13.75, y + 1.5, u, fontsize=7.2, color=INK2, ha="center", va="center")
    ax.set_ylim(-1.8, 41.5)
    fig.set_size_inches(6.5, 6.5 * 43.3 / 100)
    ax.text(13.75, 39.4, "Known facts", fontsize=8.5, color=INK2, ha="center", va="center", style="italic")
    ax.text(66, 39.4, "Rules fire one after another", fontsize=8.5, color=INK2, ha="center", va="center", style="italic")
    steps = [("R1", "Eligible", 31, 29.4), ("R2", "RecommendAdmission", 44, 20.6), ("R4", "NeedEligible", 57, 11.2), ("R6", "RecommendNeedAward", 70, 1.6)]
    for i, (r_, c_, x, y) in enumerate(steps):
        kind = "human" if i == 3 else "model"
        ax.add_patch(FancyBboxPatch((x, y), 29, 5.6, boxstyle="round,pad=0,rounding_size=1", fc=THEME[kind][0], ec=THEME[kind][1], lw=1.4, zorder=4))
        ax.text(x + 3.2, y + 2.8, r_, fontsize=8.5, fontweight="bold", color=THEME[kind][1], ha="center", va="center", zorder=5)
        ax.text(x + 16.5, y + 2.8, c_, fontsize=8.5, fontweight="semibold", color=THEME[kind][2], ha="center", va="center", zorder=5)
        if i:
            px, py = steps[i - 1][2:]
            path(ax, [(px + 19, py), (px + 19, y + 5.6 + 0.01), (px + 19, y + 5.6)] if False else [(px + 20, py - 0.1), (px + 20, y + 5.8)], color=THEME["model"][1], lw=1.4)
    for (_, _, y), (sx, sy) in zip(facts, ((31, 33.8), (31, 30.8), (44, 23), (57, 14.6), (57, 12.8), (70, 3.4))):
        arrow(ax, (26.7, y + 2.6), (sx - 0.2, sy), color=THEME["data"][1], lw=1.1, z=3)
    save(fig, "forward_chaining")


if __name__ == "__main__":
    architecture()
    journey()
    chaining()
    print("written to", HERE)
