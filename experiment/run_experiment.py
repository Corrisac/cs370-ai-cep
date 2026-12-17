"""CEP Phase 1: compare four AI approaches on synthetic admission data,
then show what fairness safeguards cost and gain.

Run:  .venv\\Scripts\\python -I experiment\\run_experiment.py
Writes tables to experiment/results/ and charts to experiment/results/figures/.
"""
import json
import time
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier, VotingClassifier
from sklearn.exceptions import ConvergenceWarning
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, average_precision_score, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier, export_text

from data import FEATURES, SENSITIVE, make_applicants
from fairness import fairness_report, max_selection_gap, selection_gaps
from ga import run_ga

warnings.filterwarnings("ignore", category=ConvergenceWarning)

SEED = 42
LAMBDA = 1.0                      # weight of the fairness penalty in the final design
LAMBDAS = [0, 0.25, 0.5, 1, 2, 4]  # sweep for the trade-off curve
CAPACITY = (0.30, 0.40)           # seats are fixed: a tuned model must admit 30-40% of applicants
HERE = Path(__file__).parent
OUT = HERE / "results"
FIG = OUT / "figures"
ALLOWED = [f for f in FEATURES if f not in SENSITIVE]
NUMERIC = ["matric_pct", "hssc_pct", "entry_test", "essay_score", "english_score",
           "reference_score", "extracurricular", "volunteer_hours"]

# Chart styling (reference palette, light mode).
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
C = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"]
GRAY = "#8c8c8c"
plt.rcParams.update({
    "font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": INK2, "xtick.color": INK2,
    "ytick.color": INK2, "axes.titlecolor": INK, "axes.titlesize": 11, "axes.titleweight": "bold",
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID,
    "grid.linewidth": 0.8, "axes.axisbelow": True, "legend.frameon": False, "savefig.dpi": 200, "savefig.bbox": "tight",
})


# ---------------------------------------------------------------- models
def imputer():
    # Median fill plus a 0/1 "was missing" column, so missingness itself is visible to the model.
    return SimpleImputer(strategy="median", add_indicator=True)


def make_rules(cw=None):
    return make_pipeline(imputer(), DecisionTreeClassifier(max_depth=4, min_samples_leaf=40,
                                                           class_weight=cw, random_state=SEED))


def make_mlp():
    return make_pipeline(imputer(), StandardScaler(),
                         MLPClassifier(hidden_layer_sizes=(32, 16), early_stopping=True,
                                       max_iter=600, random_state=SEED))


def make_lr(cw=None):
    return make_pipeline(imputer(), StandardScaler(), LogisticRegression(max_iter=2000, class_weight=cw))


def make_ensemble(cw=None):
    vote = VotingClassifier([
        ("boosting", HistGradientBoostingClassifier(max_iter=200, learning_rate=0.05,
                                                    class_weight=cw, random_state=SEED)),
        ("forest", RandomForestClassifier(n_estimators=300, min_samples_leaf=5, class_weight=cw,
                                          n_jobs=-1, random_state=SEED)),
        ("logistic", LogisticRegression(max_iter=2000, class_weight=cw)),
    ], voting="soft")
    return make_pipeline(imputer(), StandardScaler(), vote)


def passes_gate(df):
    """Hand-written eligibility rules. A missing value never fails the gate:
    the case is sent to a human instead."""
    fail = (df["hssc_pct"] < 50) | (df["entry_test"] < 33)
    return ~fail.to_numpy()


class Model:
    def __init__(self, name, pipe, features, threshold=0.5, gate=False):
        self.name, self.pipe, self.features = name, pipe, list(features)
        self.threshold, self.gate, self.train_s = threshold, gate, 0.0

    def fit(self, df, y, w=None):
        t0 = time.perf_counter()
        kw = {} if w is None else {f"{self.pipe.steps[-1][0]}__sample_weight": w}
        self.pipe.fit(df[self.features], y, **kw)
        self.train_s = time.perf_counter() - t0
        return self

    def proba(self, df):
        return self.pipe.predict_proba(df[self.features])[:, 1]

    def predict(self, df):
        pred = self.proba(df) >= self.threshold
        if self.gate:
            pred &= passes_gate(df)
        return pred.astype(int)

    def size(self):
        est = self.pipe[-1]
        if isinstance(est, DecisionTreeClassifier):
            return f"{est.get_n_leaves()} IF-THEN rules"
        if isinstance(est, MLPClassifier):
            n = sum(w.size for w in est.coefs_) + sum(b.size for b in est.intercepts_)
            return f"{n:,} weights"
        if isinstance(est, LogisticRegression):
            return f"{est.coef_.size} weights"
        if isinstance(est, VotingClassifier):
            gb, rf = est.named_estimators_["boosting"], est.named_estimators_["forest"]
            return f"{gb.n_iter_ + len(rf.estimators_)} trees + 1 linear model"
        return "?"


def evaluate(m, df, target="admitted"):
    pred = m.predict(df)
    r = {"model": m.name,
         "accuracy_vs_past": accuracy_score(df[target], pred),
         "f1_vs_past": f1_score(df[target], pred),
         "accuracy_vs_true": accuracy_score(df["truly_qualified"], pred),
         "admit_rate": pred.mean()}
    r.update(fairness_report(pred, df))
    r["train_seconds"] = m.train_s
    r["size"] = m.size()
    return r


def reweigh(df, y):
    """Kamiran & Calders reweighing: weight = P(group) P(label) / P(group, label),
    so each (group, label) pair counts as if group and label were independent."""
    g = df["income_band"].eq(0).astype(int).to_numpy() * 2 + df["rural"].to_numpy()
    y = np.asarray(y)
    w = np.empty(len(y))
    for gv in np.unique(g):
        for yv in (0, 1):
            m = (g == gv) & (y == yv)
            if m.any():
                w[m] = (g == gv).mean() * (y == yv).mean() / m.mean()
    return w


def lr_fitness(train, val, candidates, lam, target="admitted", metric="accuracy", cw=None):
    """Fitness for the GA. Logistic regression is refitted for each new feature
    subset (cached), the threshold gene is applied on validation data."""
    cache, ytr, yv = {}, train[target].to_numpy(), val[target].to_numpy()

    def probs(mask):
        if mask not in cache:
            feats = [f for f, b in zip(candidates, mask) if b]
            cache[mask] = make_lr(cw).fit(train[feats], ytr).predict_proba(val[feats])[:, 1]
        return cache[mask]

    def fitness(mask, t):
        pred = (probs(mask) >= t).astype(int)
        if target == "admitted" and not CAPACITY[0] <= pred.mean() <= CAPACITY[1]:
            return -1.0  # breaks the seat limit
        base = accuracy_score(yv, pred) if metric == "accuracy" else f1_score(yv, pred, zero_division=0)
        return base - lam * max_selection_gap(pred, val) if lam else base

    return fitness


def tune_threshold(p, df, y, lam=0.0, gate=None, metric="accuracy"):
    best, best_t = -np.inf, 0.5
    for t in np.arange(0.05, 0.951, 0.01):
        pred = p >= t
        if gate is not None:
            pred &= gate
        pred = pred.astype(int)
        if metric == "accuracy" and not CAPACITY[0] <= pred.mean() <= CAPACITY[1]:
            continue
        s = accuracy_score(y, pred) if metric == "accuracy" else f1_score(y, pred, zero_division=0)
        if lam:
            s -= lam * max_selection_gap(pred, df)
        if s > best:
            best, best_t = s, round(float(t), 2)
    return best_t


def build_hybrid(train, val, lam, seed=SEED):
    """Rules gate + GA (fairness-aware) feature selection + reweighed ensemble
    + fairness-aware threshold. Sensitive attributes are never candidates."""
    ytr = train["admitted"]
    t0 = time.perf_counter()
    bits, _, _, history = run_ga(len(ALLOWED), lr_fitness(train, val, ALLOWED, lam), seed=seed)
    feats = [f for f, b in zip(ALLOWED, bits) if b]
    ga_s = time.perf_counter() - t0
    m = Model("Hybrid", make_ensemble(), feats, gate=True).fit(train, ytr, reweigh(train, ytr))
    m.threshold = tune_threshold(m.proba(val), val, val["admitted"], lam, passes_gate(val))
    m.train_s += ga_s
    return m, history


# ---------------------------------------------------------------- helpers
def md_table(df, cols, fmt):
    head = "| " + " | ".join(cols.values()) + " |\n|" + "---|" * len(cols) + "\n"
    rows = ""
    for _, r in df.iterrows():
        rows += "| " + " | ".join(fmt.get(c, "{}").format(r[c]) for c in cols) + " |\n"
    return head + rows


def corrupt(df, missing=0.0, noise=0.0, rng=None):
    d = df.copy()
    for c in NUMERIC:
        if noise:
            d[c] = d[c] + rng.normal(0, noise * df[c].std(), len(d))
        if missing:
            d.loc[rng.random(len(d)) < missing, c] = np.nan
    return d


# ---------------------------------------------------------------- main
def main():
    OUT.mkdir(exist_ok=True)
    FIG.mkdir(exist_ok=True)
    df = make_applicants(seed=SEED)
    df.to_csv(OUT / "applicants_synthetic.csv", index=False)
    train, rest = train_test_split(df, test_size=0.4, stratify=df["admitted"], random_state=SEED)
    val, test = train_test_split(rest, test_size=0.5, stratify=rest["admitted"], random_state=SEED)
    ytr = train["admitted"]
    print(f"train {len(train)}  val {len(val)}  test {len(test)}")

    # ---- A. The four approaches, as a typical team would first build them (all fields, accuracy only)
    rules = Model("Symbolic rules", make_rules(), FEATURES).fit(train, ytr)
    mlp = Model("Neural network", make_mlp(), FEATURES).fit(train, ytr)
    t0 = time.perf_counter()
    bits, t_ga, _, ga_hist0 = run_ga(len(FEATURES), lr_fitness(train, val, FEATURES, 0), seed=SEED)
    ga_feats = [f for f, b in zip(FEATURES, bits) if b]
    ga_s = time.perf_counter() - t0
    ga = Model("Genetic algorithm", make_lr(), ga_feats, threshold=round(t_ga, 2)).fit(train, ytr)
    ga.train_s += ga_s
    ens = Model("Ensemble", make_ensemble(), FEATURES).fit(train, ytr)
    approaches = [rules, mlp, ga, ens]
    comp = pd.DataFrame([evaluate(m, test) for m in approaches])
    comp.to_csv(OUT / "comparison_admission.csv", index=False)
    print(comp[["model", "accuracy_vs_past", "accuracy_vs_true", "max_sel_gap", "train_seconds"]].round(3))

    names = rules.pipe[0].get_feature_names_out(FEATURES)
    rule_text = export_text(rules.pipe[-1], feature_names=list(names), decimals=1)
    (OUT / "rules_admission.txt").write_text(rule_text)

    # ---- B. Fairness ladder: start from the most accurate model and add one safeguard at a time
    l1 = Model("Remove sensitive fields", make_ensemble(), ALLOWED).fit(train, ytr)
    bits_f, _, _, ga_hist = run_ga(len(ALLOWED), lr_fitness(train, val, ALLOWED, LAMBDA), seed=SEED)
    fair_feats = [f for f, b in zip(ALLOWED, bits_f) if b]
    l2 = Model("+ GA fairness-aware feature choice", make_ensemble(), fair_feats).fit(train, ytr)
    l3 = Model("+ Reweighing", make_ensemble(), fair_feats).fit(train, ytr, reweigh(train, ytr))
    hybrid = Model("+ Rules gate & fair threshold (final hybrid)", l3.pipe, fair_feats, gate=True)
    hybrid.threshold = tune_threshold(hybrid.proba(val), val, val["admitted"], LAMBDA, passes_gate(val))
    hybrid.train_s = l3.train_s
    base = Model("Ensemble, all fields (most accurate)", ens.pipe, FEATURES)
    base.train_s = ens.train_s
    ladder = pd.DataFrame([evaluate(m, test) for m in [base, l1, l2, l3, hybrid]])
    ladder.to_csv(OUT / "fairness_ladder.csv", index=False)
    print(ladder[["model", "accuracy_vs_past", "accuracy_vs_true", "max_sel_gap"]].round(3))

    # Human-review load of the hybrid: key data missing, or score close to the cut-off.
    p = hybrid.proba(test)
    missing_key = test[["hssc_pct", "entry_test"]].isna().any(axis=1).to_numpy()
    borderline = np.abs(p - hybrid.threshold) < 0.05
    review = {"missing_key_data": missing_key.mean(), "borderline": borderline.mean(),
              "total_flagged": (missing_key | borderline).mean(),
              "gate_failed": (~passes_gate(test)).mean()}

    # ---- C. Trade-off curve: the full hybrid at different fairness weights
    sweep = []
    for lam in LAMBDAS:
        m, _ = build_hybrid(train, val, lam)
        r = evaluate(m, test)
        r.update(lam=lam, n_features=len(m.features), features=", ".join(m.features), threshold=m.threshold)
        sweep.append(r)
        print(f"lambda {lam}: acc_past {r['accuracy_vs_past']:.3f} acc_true {r['accuracy_vs_true']:.3f} gap {r['max_sel_gap']:.3f}")
    sweep = pd.DataFrame(sweep)
    sweep.to_csv(OUT / "tradeoff_sweep.csv", index=False)

    # ---- D. Scholarship (rare class, 8%): imbalance handling
    yts, yvs = train["scholarship"], val["scholarship"]
    s_rules = Model("Symbolic rules", make_rules("balanced"), FEATURES).fit(train, yts)
    s_mlp = Model("Neural network", make_mlp(), FEATURES).fit(train, yts)
    t0 = time.perf_counter()
    sb, st, _, _ = run_ga(len(FEATURES), lr_fitness(train, val, FEATURES, 0, "scholarship", "f1", "balanced"), seed=SEED)
    s_ga = Model("Genetic algorithm", make_lr("balanced"), [f for f, b in zip(FEATURES, sb) if b],
                 threshold=round(st, 2)).fit(train, yts)
    s_ga.train_s += time.perf_counter() - t0
    s_ens = Model("Ensemble", make_ensemble("balanced"), FEATURES).fit(train, yts)
    for m in (s_rules, s_mlp, s_ens):
        m.threshold = tune_threshold(m.proba(val), val, yvs, metric="f1")
    s_naive = Model("Ensemble, no imbalance handling", make_ensemble(), FEATURES).fit(train, yts)
    sch = []
    for m in (s_rules, s_mlp, s_ga, s_ens, s_naive):
        pred, pr = m.predict(test), m.proba(test)
        y = test["scholarship"]
        sch.append({"model": m.name, "pr_auc": average_precision_score(y, pr), "f1": f1_score(y, pred),
                    "recall": recall_score(y, pred), "precision": precision_score(y, pred, zero_division=0),
                    "threshold": m.threshold})
    sch = pd.DataFrame(sch)
    sch.to_csv(OUT / "scholarship_imbalance.csv", index=False)
    print(sch.round(3))

    # ---- E. Robustness to extra missing values and noise (test set only)
    rng = np.random.default_rng(SEED)
    robust_models = approaches + [hybrid]
    labels = ["Symbolic rules", "Neural network", "Genetic algorithm", "Ensemble", "Hybrid (ours)"]
    rob = []
    for kind, levels in (("missing", [0, 0.1, 0.2, 0.3, 0.4]), ("noise", [0, 0.25, 0.5, 0.75, 1.0])):
        for lvl in levels:
            reps = 5 if lvl else 1
            accs = np.zeros(len(robust_models))
            for _ in range(reps):
                d = corrupt(test, **{kind: lvl}, rng=rng)
                accs += [accuracy_score(test["admitted"], m.predict(d)) for m in robust_models]
            for lab, a in zip(labels, accs / reps):
                rob.append({"kind": kind, "level": lvl, "model": lab, "accuracy_vs_past": a})
    rob = pd.DataFrame(rob)
    rob.to_csv(OUT / "robustness.csv", index=False)

    # ---- F. Explanations for the hybrid
    pi = permutation_importance(hybrid.pipe, test[fair_feats], test["admitted"], scoring="accuracy",
                                n_repeats=10, random_state=SEED)
    importance = pd.Series(pi.importances_mean, index=fair_feats).sort_values(ascending=False)
    importance.to_csv(OUT / "hybrid_feature_importance.csv", header=["accuracy_drop"])

    med = train[fair_feats].median()
    pt = hybrid.proba(test)
    cand = test[(test["income_band"] == 0) & (test["truly_qualified"] == 1) & passes_gate(test)
                & (pt < hybrid.threshold) & (pt > hybrid.threshold - 0.15)
                & test[fair_feats].notna().all(axis=1).to_numpy()]
    row = cand.iloc[[0]] if len(cand) else test.iloc[[0]]
    p0 = hybrid.proba(row)[0]
    contrib = {}
    for f in fair_feats:
        alt = row.copy()
        alt[f] = med[f]
        contrib[f] = p0 - hybrid.proba(alt)[0]  # >0: this applicant's value raised the score vs a typical one
    top = sorted(contrib.items(), key=lambda kv: -abs(kv[1]))[:4]
    flip_feat = "entry_test" if "entry_test" in fair_feats else fair_feats[0]
    needed = None
    alt = row.copy()
    for k in range(1, 41):
        alt[flip_feat] = row[flip_feat].iloc[0] + k
        if hybrid.predict(alt)[0] == 1:
            needed = k
            break
    explanation = {
        "applicant": {f: (None if pd.isna(row[f].iloc[0]) else float(row[f].iloc[0])) for f in fair_feats},
        "group": {"income_band": int(row["income_band"].iloc[0]), "rural": int(row["rural"].iloc[0]),
                  "female": int(row["female"].iloc[0])},
        "score": float(p0), "threshold": hybrid.threshold,
        "recommendation": "admit" if p0 >= hybrid.threshold else "not recommended",
        "sent_to_human_review": bool(abs(p0 - hybrid.threshold) < 0.05),
        "top_factors": [{"feature": f, "value": explanation_value(row, f), "typical": float(med[f]),
                         "effect_on_score": float(v)} for f, v in top],
        "counterfactual": {"feature": flip_feat, "points_needed": needed},
    }
    (OUT / "sample_explanation.json").write_text(json.dumps(explanation, indent=2))

    # ---- G. Figures
    fig_tradeoff(comp, sweep)
    fig_ladder(ladder)
    fig_group_gaps(test, ens, hybrid)
    fig_robustness(rob, labels)
    fig_ga(ga_hist)

    # ---- H. Summary
    write_summary(df, comp, ladder, sweep, sch, rob, importance, explanation, review,
                  ga_feats, t_ga, fair_feats, hybrid.threshold, rule_text)
    print("done ->", OUT)


def explanation_value(row, f):
    v = row[f].iloc[0]
    return None if pd.isna(v) else float(v)


# ---------------------------------------------------------------- figures
def pct(x):
    return 100 * np.asarray(x, dtype=float)


def fig_tradeoff(comp, sweep):
    chosen = sweep[sweep["lam"] == LAMBDA].iloc[0]
    ens = comp[comp["model"] == "Ensemble"].iloc[0]
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), sharex=True)
    for ax, col, title in ((axes[0], "accuracy_vs_past", "Agreement with past (biased) decisions"),
                           (axes[1], "accuracy_vs_true", "Accuracy against true qualification")):
        ax.scatter(pct(comp["max_sel_gap"]), pct(comp[col]), s=60, color=GRAY, edgecolor="white", lw=2,
                   zorder=3, label="The four approaches (accuracy only)")
        # label placement per panel: (dx, dy, horizontal alignment)
        place = {"Ensemble": (0, 10, "center"), "Symbolic rules": (-8, 0, "right"),
                 "Neural network": (0, -13, "center"),
                 "Genetic algorithm": (0, -13, "center") if col == "accuracy_vs_past" else (0, 10, "center")}
        for _, r in comp.iterrows():
            dx, dy, ha = place[r["model"]]
            ax.annotate(r["model"], (100 * r["max_sel_gap"], 100 * r[col]), textcoords="offset points",
                        xytext=(dx, dy), fontsize=8, color=INK, ha=ha, va="center")
        ax.scatter([100 * chosen["max_sel_gap"]], [100 * chosen[col]], s=90, color=C[0], edgecolor="white",
                   lw=2, zorder=4, label="Our hybrid (λ = 1)")
        ax.annotate("Our hybrid", (100 * chosen["max_sel_gap"], 100 * chosen[col]), textcoords="offset points",
                    xytext=(0, 10), fontsize=9, color=INK, ha="center", fontweight="bold")
        ax.annotate("", xy=(100 * chosen["max_sel_gap"] + 0.4, 100 * chosen[col]),
                    xytext=(100 * ens["max_sel_gap"] - 0.4, 100 * ens[col]),
                    arrowprops=dict(arrowstyle="-|>", color=C[0], lw=1.5, shrinkA=6, shrinkB=6))
        ax.set_title(title, loc="left")
        ax.set_xlabel("Largest admit-rate gap between groups (pp)")
        ax.set_xlim(4, 25)
        lo = min(comp[col].min(), chosen[col]) * 100
        ax.set_ylim(lo - 1.5, max(comp[col].max(), chosen[col]) * 100 + 1.5)
    axes[0].set_ylabel("Accuracy (%)")
    axes[1].legend(loc="upper right", fontsize=8)
    fig.suptitle("From the most accurate model to our hybrid: fairer, and closer to the truth",
                 x=0.01, y=1.02, ha="left", fontsize=12, fontweight="bold", color=INK)
    fig.text(0.01, -0.04, "Synthetic data (5,000 made-up applicants), test set of 1,000. Accuracy axes do not start at 0.",
             fontsize=8, color=INK2)
    fig.savefig(FIG / "fig_tradeoff.png")
    plt.close(fig)


def fig_ladder(ladder):
    labels = ["All fields\n(most accurate)", "Remove\nsensitive fields", "+ GA fair\nfeature choice",
              "+ Reweighing", "+ Rules gate &\nfair threshold"]
    y = np.arange(len(labels))[::-1]
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), sharey=True)
    specs = ((axes[0], "max_sel_gap", "Largest admit-rate gap (pp)", C[1]),
             (axes[1], "accuracy_vs_past", "Agreement with past decisions (%)", C[0]))
    for ax, col, title, color in specs:
        vals = pct(ladder[col])
        ax.barh(y, vals, color=color, height=0.55)
        for yi, v in zip(y, vals):
            ax.text(v + vals.max() * 0.01, yi, f"{v:.1f}", va="center", fontsize=9, color=INK)
        ax.set_title(title, loc="left")
        ax.grid(axis="y", visible=False)
        if col == "accuracy_vs_past":
            ax.set_xlim(50, 100)
    axes[0].set_yticks(y, labels)
    fig.suptitle("Adding safeguards one at a time (test set)", x=0.01, y=1.03, ha="left",
                 fontsize=12, fontweight="bold", color=INK)
    fig.text(0.01, -0.03, "Synthetic data. Accuracy axis starts at 50%.", fontsize=8, color=INK2)
    fig.savefig(FIG / "fig_fairness_ladder.png")
    plt.close(fig)


def fig_group_gaps(test, ens, hybrid):
    sources = [("Past committee decisions", test["admitted"].to_numpy(), GRAY),
               ("Most accurate model (ensemble, all fields)", ens.predict(test), C[1]),
               ("Our hybrid", hybrid.predict(test), C[0])]
    groups = [("income", "Low income vs others"), ("rural", "Rural vs urban"), ("gender", "Female vs male")]
    y = np.arange(len(groups))[::-1]
    fig, ax = plt.subplots(figsize=(8, 3.6))
    h = 0.24
    for i, (name, pred, color) in enumerate(sources):
        gaps = selection_gaps(pred, test)
        vals = [100 * gaps[g] for g, _ in groups]
        ax.barh(y + (1 - i) * h, vals, height=h - 0.03, color=color, label=name)
        for yi, v in zip(y + (1 - i) * h, vals):
            ax.text(v + (0.4 if v >= 0 else -0.4), yi, f"{v:.1f}", va="center",
                    ha="left" if v >= 0 else "right", fontsize=8, color=INK)
    ax.axvline(0, color=INK2, lw=1)
    ax.set_yticks(y, [g[1] for g in groups])
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("How many percentage points less often the group is admitted")
    ax.legend(loc="lower right", fontsize=8)
    ax.set_title("Admit-rate gap by group (0 = equal; truly qualified share is equal in every group)",
                 loc="left", fontsize=10)
    fig.savefig(FIG / "fig_group_gaps.png")
    plt.close(fig)


def fig_robustness(rob, labels):
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), sharey=True)
    for ax, kind, xlabel in ((axes[0], "missing", "Extra share of values blanked (%)"),
                             (axes[1], "noise", "Noise added (× each field's std. dev.)")):
        sub = rob[rob["kind"] == kind]
        colors = {"Hybrid (ours)": C[0], "Ensemble": C[1], "Symbolic rules": C[2],
                  "Neural network": C[3], "Genetic algorithm": C[4]}
        for lab in labels:
            s = sub[sub["model"] == lab]
            x = pct(s["level"]) if kind == "missing" else s["level"].to_numpy()
            ax.plot(x, pct(s["accuracy_vs_past"]), "-o", color=colors[lab], lw=2, ms=5, label=lab)
        ax.set_xlabel(xlabel)
        ax.set_title("Missing values" if kind == "missing" else "Noisy values", loc="left")
    axes[0].set_ylabel("Agreement with past decisions (%)")
    axes[1].legend(loc="lower left", fontsize=8)
    fig.suptitle("Robustness on the test set (average of 5 runs)", x=0.01, y=1.02, ha="left",
                 fontsize=12, fontweight="bold", color=INK)
    fig.savefig(FIG / "fig_robustness.png")
    plt.close(fig)


def fig_ga(history):
    best, mean = zip(*history)
    fig, ax = plt.subplots(figsize=(6, 3.4))
    gens = np.arange(len(best))
    ax.plot(gens, best, color=C[0], lw=2, label="Best chromosome")
    ax.plot(gens, mean, color=C[1], lw=2, label="Population average")
    ax.set_xlabel("Generation")
    ax.set_ylabel("Fitness = accuracy − λ × gap")
    ax.set_title("Genetic algorithm convergence (λ = 1)", loc="left")
    fig.text(0.01, -0.04, "Dips in the average: offspring that break the 30–40% seat limit score −1.",
             fontsize=8, color=INK2)
    ax.legend(loc="lower right", fontsize=8)
    fig.savefig(FIG / "fig_ga_convergence.png")
    plt.close(fig)


# ---------------------------------------------------------------- summary
def write_summary(df, comp, ladder, sweep, sch, rob, importance, expl, review,
                  ga_feats, t_ga, fair_feats, thr, rule_text):
    p = "{:.1%}"
    fair_cols = {"model": "Model", "accuracy_vs_past": "Acc. vs past", "accuracy_vs_true": "Acc. vs truth", "admit_rate": "Admit rate",
                 "sel_gap_income": "Gap: income", "sel_gap_rural": "Gap: rural", "sel_gap_gender": "Gap: gender",
                 "eo_gap_income": "Qualified gap: income", "min_ratio": "Lowest ratio", "train_seconds": "Train (s)",
                 "size": "Model size"}
    fmt = {c: p for c in fair_cols if c not in ("model", "min_ratio", "train_seconds", "size")}
    fmt["min_ratio"] = "{:.2f}"
    fmt["train_seconds"] = "{:.2f}"
    miss = rob[(rob["kind"] == "missing")].pivot(index="model", columns="level", values="accuracy_vs_past")
    noise = rob[(rob["kind"] == "noise")].pivot(index="model", columns="level", values="accuracy_vs_past")
    drop = pd.DataFrame({"model": miss.index, "drop_missing_40": miss[0] - miss[0.4],
                         "drop_noise_1sd": noise[0] - noise[1.0]})
    s = f"""# CEP Phase 1 – Experiment results

Synthetic data only: {len(df):,} made-up applicants, generated by `experiment/data.py` (seed {SEED}).
Split 60/20/20 into train / validation / test. All numbers below are on the **test set** ({int(len(df) * 0.2):,} applicants).

**Built into the data on purpose**
- True ability has the same spread in every group, so about 35% of each group is truly qualified.
- Low-income and rural applicants score lower on measured tests: they have the same ability but fewer resources.
- Past committee decisions also penalise low-income, rural and female applicants directly.
- About 5–12% of values are missing. Low-income applicants leave the income field blank more often.
- Scholarships are rare: 8% of applicants.

**What the measures mean**
- **Acc. vs past:** how often the model agrees with past committee decisions. This is the usual "accuracy", but it rewards copying old bias.
- **Acc. vs truth:** how often the model agrees with who is truly qualified. Only a synthetic study can measure this.
- **Gap:** how many percentage points more often the advantaged group is admitted (others vs low-income, urban vs rural, male vs female). 0 means equal.
- **Qualified gap:** the same gap, counted among truly qualified applicants only (equal opportunity).
- **Lowest ratio:** the four-fifths rule. For each group, the lower admit rate divided by the higher one; the table shows the worst of the three groups. Below 0.80 signals adverse impact.

## 1. The four approaches (admission, built for accuracy only, all fields)

{md_table(comp, fair_cols, fmt)}
- The GA searched {len(FEATURES)} fields plus the cut-off over 40 generations of 50 chromosomes. It kept {len(ga_feats)} fields ({', '.join(ga_feats)}) and a cut-off of {t_ga:.2f}.
- The learned rules (decision tree, depth 4) are in `rules_admission.txt`.

## 2. Fairness ladder: start from the most accurate model, add one safeguard at a time

{md_table(ladder, fair_cols, fmt)}
- Sensitive fields that are never used for the admission decision: {', '.join(SENSITIVE)}.
- With the fairness penalty (λ = {LAMBDA}), the GA kept these fields: {', '.join(fair_feats)}.
- Final cut-off: {thr:.2f}.
- Admission models tuned on validation data (GA and thresholds) must admit {CAPACITY[0]:.0%}–{CAPACITY[1]:.0%} of applicants, because seats are fixed.
- The rules gate rejects an applicant only when a known HSSC mark is below 50% or a known entry-test score is below 33. A missing value goes to a human instead of being rejected.

**Human-review load of the final hybrid (test set)**
- {review['missing_key_data']:.1%} of applicants are missing key data.
- {review['borderline']:.1%} have a score within 0.05 of the cut-off.
- **{review['total_flagged']:.1%} in total are sent to the committee for a closer look.**
- {review['gate_failed']:.1%} fail the rules gate.

## 3. Trade-off sweep (full hybrid at different fairness weights λ)

{md_table(sweep, {'lam': 'λ', 'accuracy_vs_past': 'Acc. vs past', 'accuracy_vs_true': 'Acc. vs truth', 'max_sel_gap': 'Largest gap', 'min_ratio': 'Lowest ratio', 'n_features': '# fields', 'threshold': 'Cut-off'}, {'lam': '{:g}', 'accuracy_vs_past': p, 'accuracy_vs_true': p, 'max_sel_gap': p, 'min_ratio': '{:.2f}', 'n_features': '{}', 'threshold': '{:.2f}'})}
## 4. Scholarships (8% positive): handling the rare class

{md_table(sch, {'model': 'Model', 'pr_auc': 'PR-AUC', 'f1': 'F1', 'recall': 'Recall', 'precision': 'Precision', 'threshold': 'Cut-off'}, {'pr_auc': '{:.3f}', 'f1': '{:.3f}', 'recall': '{:.3f}', 'precision': '{:.3f}', 'threshold': '{:.2f}'})}
- Rules, GA and ensemble use class weighting, and their cut-off is tuned on validation data for F1.
- The neural network has no class-weight option in scikit-learn, so only its cut-off is tuned.
- The last row is the ensemble with no imbalance handling and a 0.5 cut-off.

## 5. Robustness (accuracy drop vs past decisions)

{md_table(drop, {'model': 'Model', 'drop_missing_40': 'Drop at +40% missing', 'drop_noise_1sd': 'Drop at 1 SD noise'}, {'drop_missing_40': p, 'drop_noise_1sd': p})}
## 6. Explainability of the final hybrid

**Global:** permutation importance, i.e. the accuracy lost when one field is shuffled.

{md_table(importance.reset_index().set_axis(['field', 'drop'], axis=1), {'field': 'Field', 'drop': 'Accuracy drop'}, {'drop': '{:.3f}'})}
**Local:** one low-income, truly qualified applicant whom the hybrid does not recommend.
- Score {expl['score']:.2f}, against a cut-off of {expl['threshold']:.2f}.
- Sent to human review: {'yes' if expl['sent_to_human_review'] else 'no'}.

Top factors (effect on the score of this applicant's value compared with a typical value):
""" + "".join(
        f"- {f['feature']}: {f['value']} (typical {f['typical']:g}) → {f['effect_on_score']:+.3f}\n"
        for f in expl["top_factors"]) + f"""
Counterfactual: {('+' + str(expl['counterfactual']['points_needed']) + ' points on ' + expl['counterfactual']['feature'] + ' would flip the recommendation to admit.') if expl['counterfactual']['points_needed'] else 'no single-field change within 40 points flips it.'}

## Figures (`results/figures/`)
- `fig_tradeoff.png`: accuracy vs fairness, with the four approaches and the hybrid curve.
- `fig_fairness_ladder.png`: the effect of each safeguard.
- `fig_group_gaps.png`: admit-rate gap by group for past decisions, the most accurate model, and our hybrid.
- `fig_robustness.png`: accuracy as values go missing or get noisy.
- `fig_ga_convergence.png`: GA best and average fitness by generation.
"""
    (OUT / "summary.md").write_text(s, encoding="utf-8")


if __name__ == "__main__":
    main()
