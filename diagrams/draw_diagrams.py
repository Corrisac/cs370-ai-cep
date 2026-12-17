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
def architecture():
    W, H = 100, 66
    fig, ax = canvas(W, H, scale=0.115)
    ax.set_xlim(-1.5, W)  # room on the left for the dashed vault line
    fig.set_size_inches((W + 1.5) * 0.115, H * 0.115)

    legend(ax, 2, 64)
    ax.text(98.5, 64, "Numbers = Part C items 1–6", fontsize=8, color=INK2, ha="right", va="center")

    # --- top band: privacy (item 5)
    box(ax, 1.5, 50.5, 97, 11, "safe", r=1.4)
    header(ax, 3, 59.2, "Privacy & data protection", "safe", "lock", 5)
    ax.text(97, 59.2, "Pakistan PDPB (draft) · GDPR principles", fontsize=7.8, color=THEME["safe"][2],
            ha="right", va="center", style="italic")
    chips = ["Consent + clear\nAI-use notice", "Collect only\nneeded fields", "Encrypted at rest\n& in transit",
             "Sensitive fields in\na separate vault", "Role-based access\n+ access log", "Retention limit,\nthen deletion"]
    cw, gap, cx = (94 - 5 * 1.0) / 6, 1.0, 3
    for i, t in enumerate(chips):
        chip(ax, cx, 51.8, cw, 4.6, t, "safe", strong=(i == 3))
        cx += cw + gap

    # --- main row
    y0, h0 = 25, 22
    # 1 intake
    box(ax, 1.5, y0, 15.5, h0, "data")
    header(ax, 2.6, y0 + h0 - 2.3, "Applicant", "data", None, 1)
    ax.text(5.8, y0 + h0 - 4.9, "data intake", fontsize=10.5, fontweight="semibold", color=THEME["data"][2],
            va="center")
    ax.text(14.6, y0 + h0 - 2.3, ICON["doc"], fontfamily=ICON_FONT, fontsize=11, color=THEME["data"][2],
            ha="center", va="center")
    bullets(ax, 2.8, y0 + 13.4, ["Online portal", "Transcripts,", "  entry-test score", "Activities, essay",
                                 "Financial-need form"], step=2.35)
    # 1 preprocessing
    box(ax, 20, y0, 15.5, h0, "data")
    header(ax, 21.1, y0 + h0 - 2.3, "Data", "data", None, 1)
    ax.text(24.3, y0 + h0 - 4.9, "preprocessing", fontsize=10.5, fontweight="semibold", color=THEME["data"][2],
            va="center")
    ax.text(33.1, y0 + h0 - 2.3, ICON["filter"], fontfamily=ICON_FONT, fontsize=11, color=THEME["data"][2],
            ha="center", va="center")
    bullets(ax, 21.3, y0 + 13.4, ["Validate, de-duplicate", "Fill gaps + add", "  “was missing” flags",
                                  "Outlier checks", "Reweigh groups"], step=2.35)

    # 2 decision support
    box(ax, 38.5, y0, 30, h0, "model", lw=1.8)
    header(ax, 39.6, y0 + h0 - 2.3, "AI decision support", "model", "robot", 2)
    steps = [("Rules gate", "eligibility"), ("GA-selected", "fields only"), ("Ensemble", "boosting + forest\n+ logistic")]
    xs, sw = [40, 49.6, 59.2], 8.2
    for i, ((a, b), sx) in enumerate(zip(steps, xs)):
        ax.add_patch(FancyBboxPatch((sx, y0 + 9.6), sw, 7.2, boxstyle="round,pad=0,rounding_size=0.8",
                                    fc="white", ec=THEME["model"][1], lw=1.1, zorder=4))
        ax.text(sx + sw / 2, y0 + 14.6, a, fontsize=8.6, fontweight="semibold", color=THEME["model"][2],
                ha="center", va="center", zorder=5)
        ax.text(sx + sw / 2, y0 + 11.9, b, fontsize=7.2, color=INK2, ha="center", va="center", zorder=5,
                linespacing=1.05)
        if i < 2:
            arrow(ax, (sx + sw + 0.15, y0 + 13.2), (xs[i + 1] - 0.15, y0 + 13.2), color=THEME["model"][1], lw=1.2)
    ax.text(53.5, y0 + 7.6, "Recommendation + confidence", fontsize=7.6, color=INK2, ha="center", va="center")
    for t, px, pw in (("Admit", 40, 8.2), ("Review", 49.6, 8.2), ("Not recommended", 59.2, 8.2)):
        ax.add_patch(FancyBboxPatch((px, y0 + 4.2), pw, 2.4, boxstyle="round,pad=0,rounding_size=1.2",
                                    fc=THEME["model"][1] if t == "Review" else "white",
                                    ec=THEME["model"][1], lw=1.0, zorder=4))
        ax.text(px + pw / 2, y0 + 5.4, t, fontsize=7.0, ha="center", va="center", zorder=5,
                color="white" if t == "Review" else THEME["model"][2], fontweight="semibold")
    ax.text(53.5, y0 + 1.9, "Scholarships: ranked by merit + financial need", fontsize=7.6,
            color=THEME["model"][2], ha="center", va="center", fontweight="semibold")

    # 6 human review
    box(ax, 72, y0, 14.5, h0, "human", lw=1.8)
    header(ax, 73.1, y0 + h0 - 2.3, "Human", "human", None, 6)
    ax.text(76.3, y0 + h0 - 4.9, "review", fontsize=10.5, fontweight="semibold", color=THEME["human"][2],
            va="center")
    ax.text(84.4, y0 + h0 - 2.3, ICON["people"], fontfamily=ICON_FONT, fontsize=11, color=THEME["human"][2],
            ha="center", va="center")
    bullets(ax, 73.2, y0 + 13.4, ["Committee sees every", "  flagged case + 10%", "  random sample",
                                  "Can override:", "  reason is logged"], step=2.35)
    ax.text(79.25, y0 + 1.7, "Humans make the final call", fontsize=7.4, color=THEME["human"][2],
            ha="center", va="center", fontweight="semibold")

    # final decision
    box(ax, 89.5, y0, 9, h0, "human")
    ax.text(94, y0 + h0 - 2.3, ICON["mail"], fontfamily=ICON_FONT, fontsize=11, color=THEME["human"][2],
            ha="center", va="center")
    ax.text(94, y0 + h0 - 5.6, "Final\ndecision", fontsize=10, fontweight="semibold", color=THEME["human"][2],
            ha="center", va="center", linespacing=1.1)
    ax.text(94, y0 + 8.5, "Letter with\nmain reasons\n\nRight to\nappeal", fontsize=8, color=INK2,
            ha="center", va="center", linespacing=1.2)

    # main-flow arrows
    mid = y0 + 13.2
    for a, b in ((17, 20), (35.5, 38.5), (68.5, 72), (86.5, 89.5)):
        arrow(ax, (a + 0.2, mid), (b - 0.2, mid), color=INK, lw=1.8, head=10)

    # 4 explainability
    box(ax, 38.5, 14.8, 26, 7.4, "safe")
    header(ax, 39.6, 19.9, "Explainability & transparency", "safe", "bulb", 4, size=10)
    ax.text(40, 16.6, "Top reasons  ·  “what would change it”  ·  model card",
            fontsize=7.9, color=INK2, va="center")
    arrow(ax, (53.5, y0 - 0.2), (53.5, 22.4), color=THEME["safe"][1], lw=1.5)
    path(ax, [(64.7, 18.5), (75.5, 18.5), (75.5, y0 - 0.2)], color=THEME["safe"][1], lw=1.5)
    label(ax, 71.0, 16.6, "reasons shown\nto reviewers", size=7)

    # appeals loop
    box(ax, 80, 14.8, 18.5, 7.4, "human")
    ax.text(81.3, 19.9, ICON["refresh"], fontfamily=ICON_FONT, fontsize=10.5, color=THEME["human"][2],
            va="center")
    ax.text(84.1, 19.9, "Appeals & outcomes", fontsize=10, fontweight="semibold", color=THEME["human"][2],
            va="center")
    ax.text(81.3, 16.6, "New reviewer re-checks the file", fontsize=7.9, color=INK2, va="center")
    arrow(ax, (94, y0 - 0.2), (94, 22.4), color=THEME["human"][1], lw=1.5)
    arrow(ax, (83.5, 22.4), (83.5, y0 - 0.2), color=THEME["human"][1], lw=1.5)

    # 3 fairness band
    box(ax, 1.5, 1.5, 97, 10.6, "safe", r=1.4)
    header(ax, 3, 9.8, "Fairness & bias monitoring", "safe", "chart", 3)
    chips = ["Gap dashboard: income ·\nregion · gender · disability", "Alert if any group\nratio < 0.80 (4/5 rule)",
             "Alert → update blocked\nuntil ethics board review", "Re-tested after\nevery update",
             "Yearly independent\naudit + public report"]
    cw, gap, cx = (94 - 4 * 1.25) / 5, 1.25, 3
    for t in chips:
        chip(ax, cx, 2.7, cw, 4.6, t, "safe")
        cx += cw + gap
    ax.text(97, 9.8, "Ethics board owns this component", fontsize=7.8, color=THEME["safe"][2],
            ha="right", va="center", style="italic")

    # links into the fairness band
    path(ax, [(38.3, y0 + 1.5), (36.9, y0 + 1.5), (36.9, 12.3)], color=THEME["safe"][1], lw=1.5, z=3)
    ax.text(36.2, 17.5, "every score\nlogged", fontsize=7, color=INK2, style="italic", ha="right",
            va="center", linespacing=1.1)
    arrow(ax, (89.25, 14.6), (89.25, 12.3), color=THEME["human"][1], lw=1.5)
    path(ax, [(1.3, 54), (-0.4, 54), (-0.4, 6.8), (1.3, 6.8)], color=THEME["safe"][1], lw=1.6, dashed=True)
    ax.text(3, 18.6, "Sensitive fields (gender,\nincome, region, disability,\nage) stay in the vault and\n"
            "go only to the fairness\nmonitor (dashed line),\nnever to the model", fontsize=7.6, color=THEME["safe"][2],
            va="center", ha="left", linespacing=1.2, style="italic")

    save(fig, "architecture")


# ---------------------------------------------------------------- 2. one applicant's journey
def step(ax, x, yc, w, kind, n, title, sub, h=9.0):
    y = yc - h / 2
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=1.0",
                                fc="white", ec=THEME[kind][1], lw=1.5, zorder=4))
    badge(ax, x + 1.7, y + h - 1.9, n, kind, r=1.05)
    ax.text(x + 3.2, y + h - 1.9, title, fontsize=8.6, fontweight="semibold", color=THEME[kind][2],
            va="center", zorder=5)
    ax.text(x + w / 2, y + 2.9, sub, fontsize=7.2, color=INK2, ha="center", va="center", zorder=5,
            linespacing=1.15)


def tag(ax, xc, y, text):
    w = len(text) * 0.62 + 1.6
    ax.add_patch(FancyBboxPatch((xc - w / 2, y - 0.85), w, 1.7, boxstyle="round,pad=0,rounding_size=0.85",
                                fc=THEME["safe"][1], ec="white", lw=1.0, zorder=6))
    ax.text(xc, y, text, fontsize=6.6, color="white", ha="center", va="center", zorder=7,
            fontweight="semibold")


def journey():
    W, H = 100, 53
    fig, ax = canvas(W, H, scale=0.115)
    lanes = [("human", "Applicant", "person", 36.5, 50), ("model", "AI system", "robot", 21.5, 35),
             ("human", "Admissions\ncommittee", "people", 6.5, 20)]
    for kind, name, icon, y0, y1 in lanes:
        fc, ec, tc, _ = THEME[kind]
        ax.add_patch(FancyBboxPatch((1, y0), 98, y1 - y0, boxstyle="round,pad=0,rounding_size=1.2",
                                    fc=fc, ec="none", alpha=0.55, zorder=1))
        ax.add_patch(FancyBboxPatch((1, y0), 11, y1 - y0, boxstyle="round,pad=0,rounding_size=1.2",
                                    fc=fc, ec=ec, lw=1.3, zorder=2))
        ym = (y0 + y1) / 2
        ax.text(6.5, ym + 2.6, ICON[icon], fontfamily=ICON_FONT, fontsize=13, color=tc, ha="center",
                va="center", zorder=3)
        ax.text(6.5, ym - 1.6, name, fontsize=9, fontweight="semibold", color=tc, ha="center",
                va="center", zorder=3, linespacing=1.1)
    ya, yi, yc = 43.25, 28.25, 13.25

    step(ax, 13.5, ya, 11, "human", 1, "Applies online", "reads the AI-use\nnotice, gives consent")
    step(ax, 26.5, yi, 11, "model", 2, "Checks data", "gaps filled and\nflagged, not penalised")
    step(ax, 39.5, yi, 11, "model", 3, "Gate + score", "recommendation with\ntop reasons + confidence")
    # decision diamond
    cx, hw, hh = 57, 5.0, 4.6
    ax.add_patch(Polygon([(cx - hw, yi), (cx, yi + hh), (cx + hw, yi), (cx, yi - hh)], closed=True,
                         fc=THEME["model"][1], ec="white", lw=1.5, zorder=4))
    ax.text(cx, yi, "Flagged?", fontsize=8.4, color="white", fontweight="semibold", ha="center",
            va="center", zorder=5)
    ax.text(63.6, yi + 3.6, "Flag if: missing data,\nnear the cut-off,\nor random 10% sample",
            fontsize=7, color=INK2, va="center", style="italic", linespacing=1.15)
    step(ax, 39.5, yc, 11, "human", 4, "Sign-off", "clear cases checked\nin batches")
    step(ax, 62.5, yc, 11, "human", 4, "Full review", "whole file + AI reasons;\nmay disagree")
    step(ax, 76, yc, 10.5, "human", 5, "Final decision", "a named member\nsigns; override\nreason logged", h=9.0)
    step(ax, 76, ya, 10.5, "human", 6, "Letter", "decision + main\nreasons, appeal route")
    step(ax, 88.5, ya, 10, "human", 7, "Appeal", "within 14 days,\nfree of charge")
    step(ax, 88.5, yc, 10, "human", 8, "Re-review", "a different member;\nupheld or changed")

    c = INK2
    path(ax, [(19, ya - 4.5), (19, yi), (26.5, yi)], color=c)
    arrow(ax, (37.5, yi), (39.5, yi), color=c)
    arrow(ax, (50.5, yi), (cx - hw, yi), color=c)
    path(ax, [(cx + hw, yi), (68, yi), (68, yc + 4.5)], color=c)
    label(ax, 65.4, yi - 1.6, "Yes", size=7.6, style="normal")
    path(ax, [(cx, yi - hh), (cx, 20.9), (45, 20.9), (45, yc + 4.5)], color=c)
    label(ax, 51.5, 20.9, "No", size=7.6, style="normal")
    arrow(ax, (73.5, yc), (76, yc), color=c)
    path(ax, [(45, yc - 4.5), (45, 7.6), (81.25, 7.6), (81.25, yc - 4.5)], color=c)
    arrow(ax, (81.25, yc + 4.5), (81.25, ya - 4.5), color=c)
    arrow(ax, (86.5, ya), (88.5, ya), color=c)
    arrow(ax, (93.5, ya - 4.5), (93.5, yc + 4.5), color=c)
    arrow(ax, (88.5, yc), (86.5, yc), color=c)

    for xc, y, t in ((19, ya + 4.5, "Transparency"), (32, yi + 4.5, "Inclusiveness"),
                     (45, yi + 4.5, "Explainability"), (68, yc + 4.5 + 0.0, "Human oversight"),
                     (81.25, ya + 4.5, "Explainability"), (93.5, ya + 4.5, "Contestability"),
                     (81.25, yc + 4.5, "Accountability")):
        tag(ax, xc, y, t)

    # audit strip
    ax.add_patch(FancyBboxPatch((1, 0.8), 98, 4.2, boxstyle="round,pad=0,rounding_size=1.0",
                                fc="white", ec=THEME["human"][1], lw=1.2, zorder=2))
    ax.text(2.8, 2.9, ICON["gavel"], fontfamily=ICON_FONT, fontsize=10, color=THEME["human"][2],
            va="center", zorder=3)
    ax.text(5.6, 2.9, "Audit log at every step:", fontsize=8.4, fontweight="semibold",
            color=THEME["human"][2], va="center", zorder=3)
    ax.text(20.6, 2.9, "data used  ·  model version  ·  score and reasons  ·  who reviewed  ·  "
            "override reason  ·  appeal outcome", fontsize=8, color=INK2, va="center", zorder=3)
    save(fig, "applicant_journey")


if __name__ == "__main__":
    architecture()
    journey()
    print("written to", HERE)
