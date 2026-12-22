"""CEP experiment, version 2.

Compares four AI approaches, a no-AI merit formula and our hybrid on synthetic applicants.
Every model fills exactly the same number of seats, and every result is an average over
20 separately generated datasets.

The design was developed on datasets 1-19 and 42. A first check on datasets 101-120 went well, but
sensitivity.py then showed that the search could drop the marks to reach its fairness target. The three
marks were made permanent, and everything reported comes from datasets 201-220, which were generated
only after that last change.

Run:  .venv\\Scripts\\python experiment\\run_experiment.py
Writes per-dataset CSVs, averages and worked examples to experiment/results/.
"""
import json
import os
import time
import warnings
from pathlib import Path

for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(v, "1")          # one thread per process: 20 datasets run side by side
warnings.filterwarnings("ignore")
os.environ["PYTHONWARNINGS"] = "ignore"

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier, VotingClassifier
from sklearn.experimental import enable_iterative_imputer  # noqa: F401
from sklearn.impute import IterativeImputer, SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier, export_text

from cleaning import add_mistakes, clean
from data import ADMIT_RATE, FEATURES, SCHOLARSHIP_RATE, SENSITIVE, make_applicants
from fairness import fairness_report, group_ratio, max_selection_gap
from ga import exhaustive, hill_climb, run_ga
from rules import KB, backward_chain, facts_for, forward_chain, known_fail
from scholarship import award

SEEDS = list(range(201, 221))
MAIN = 201                                  # dataset used for the worked examples only
LAMBDAS = [0, 0.25, 0.5, 1, 2, 4]
PROXY_LIMIT = 0.10                          # fixed before looking at any result
FIELD_COST = 0.003                          # a field must add 0.3 points of agreement to be worth using
RATIO_LINE = 0.80                           # four-fifths rule
DEV_TARGET = 0.85                           # what the search aims for, to leave room for yearly variation
SHARES = [0, 0.05, 0.10, 0.15]              # share of seats that may be context seats (policy cap: 15%)
OUT = Path(__file__).parent / "results"
ALLOWED = [f for f in FEATURES if f not in SENSITIVE]
MARKS = ["matric_pct", "hssc_pct", "entry_test"]
NUMERIC = MARKS + ["essay_score", "english_score", "reference_score", "extracurricular", "volunteer_hours"]
MERIT = {"entry_test": 0.75, "hssc_pct": 0.15, "matric_pct": 0.10}   # NUST's published merit formula


# ---------------------------------------------------------------- models
def fill_seats(score, seats, blocked=None):
    """Admit the top applicants by score until the seats run out."""
    s = np.asarray(score, float).copy()
    if blocked is not None:
        s[blocked] = -np.inf
    out = np.zeros(len(s), int)
    out[np.argsort(-s, kind="stable")[:seats]] = 1
    return out


def is_context(df):
    """Applicants who may fill a context seat: low-income home or rural area."""
    return (df["income_band"].eq(0) | df["rural"].eq(1)).to_numpy()


def fill_with_context(score, seats, share, context, blocked=None):
    """Open seats go to the top scores. The last few seats ('share') go to the best-scoring
    applicants still waiting who come from a low-income home or a rural area.
    The score itself never changes. Returns 0 = no, 1 = open seat, 2 = context seat."""
    s = np.asarray(score, float).copy()
    if blocked is not None:
        s[blocked] = -np.inf
    k = int(round(share * seats))
    out = fill_seats(s, seats - k)
    wait = np.where(context & (out == 0), s, -np.inf)
    out[np.argsort(-wait, kind="stable")[:k]] = 2
    return out


def base_model(kind, seed, cw=None, indicator=True):
    imp = SimpleImputer(strategy="median", add_indicator=indicator)
    if kind == "tree":
        return make_pipeline(imp, DecisionTreeClassifier(max_depth=4, min_samples_leaf=40, class_weight=cw, random_state=seed))
    if kind == "mlp":
        return make_pipeline(imp, StandardScaler(), MLPClassifier((32, 16), early_stopping=True, max_iter=600, random_state=seed))
    if kind == "logit":
        return make_pipeline(imp, StandardScaler(), LogisticRegression(max_iter=2000, class_weight=cw))
    return make_pipeline(imp, StandardScaler(), VotingClassifier([
        ("boosting", HistGradientBoostingClassifier(max_iter=200, learning_rate=0.05, class_weight=cw, random_state=seed)),
        ("forest", RandomForestClassifier(300, min_samples_leaf=5, class_weight=cw, random_state=seed)),
        ("logistic", LogisticRegression(max_iter=2000, class_weight=cw))], voting="soft"))


def fast_logit(A, y, w=None):
    """Logistic regression by Newton's method: same model as scikit-learn's default (L2, C = 1),
    but quick enough to refit thousands of times inside the search. Returns weights, intercept."""
    X = np.c_[A, np.ones(len(A))]
    w = np.ones(len(A)) if w is None else w
    pen = np.ones(X.shape[1])
    pen[-1] = 0
    b = np.zeros(X.shape[1])
    for _ in range(30):
        p = 1 / (1 + np.exp(-X @ b))
        grad = X.T @ (w * (p - y)) + pen * b
        step = np.linalg.solve((X * (w * p * (1 - p))[:, None]).T @ X + np.diag(pen), grad)
        b -= step
        if np.abs(step).max() < 1e-7:
            break
    return b[:-1], b[-1]


def reweigh(df, y):
    """Kamiran & Calders: weight = P(group) P(outcome) / P(group, outcome)."""
    g = df["income_band"].eq(0).to_numpy() * 2 + df["rural"].to_numpy()
    y, w = np.asarray(y), np.ones(len(df))
    for gv in np.unique(g):
        for yv in (0, 1):
            m = (g == gv) & (y == yv)
            if m.any():
                w[m] = (g == gv).mean() * (y == yv).mean() / m.mean()
    return w


def proxy_table(dev):
    """How much does each non-mark field reveal about income or region beyond the marks?
    Partial correlation: correlate what is left of both after removing the effect of the three marks."""
    X = np.c_[np.ones(len(dev)), dev[MARKS].fillna(dev[MARKS].median())]
    left = lambda v: v - X @ np.linalg.lstsq(X, v, rcond=None)[0]
    low, rural = left(dev["income_band"].eq(0).to_numpy(float)), left(dev["rural"].to_numpy(float))
    rows = []
    for f in ALLOWED:
        if f in MARKS:
            continue
        v = left(dev[f].fillna(dev[f].median()).to_numpy(float))
        a, b = np.corrcoef(v, low)[0, 1], np.corrcoef(v, rural)[0, 1]
        rows.append({"field": f, "income": a, "region": b, "proxy": max(abs(a), abs(b)) > PROXY_LIMIT})
    return pd.DataFrame(rows)


class Folds:
    """Out-of-fold logistic scores for any set of fields, cached. Used by all searches."""

    def __init__(self, dev, seed, weighted):
        self.dev, self.weighted, self.cache, self.done = dev, weighted, {}, {}
        self.context, self.blocked = is_context(dev), known_fail(dev)
        self.y = dev["admitted"].to_numpy()
        self.seats = int(round(ADMIT_RATE * len(dev)))
        self.parts = []
        for tr, va in StratifiedKFold(4, shuffle=True, random_state=seed).split(dev, self.y):
            sc = make_pipeline(SimpleImputer(strategy="median"), StandardScaler())
            A = sc.fit_transform(dev.iloc[tr][FEATURES])
            self.parts.append((tr, va, A, sc.transform(dev.iloc[va][FEATURES]),
                               reweigh(dev.iloc[tr], self.y[tr]) if weighted else None))

    def scores(self, fields):
        key = frozenset(fields)
        if key not in self.cache:
            cols = [FEATURES.index(f) for f in sorted(key)]
            s, backwards = np.empty(len(self.dev)), False
            for tr, va, A, B, w in self.parts:
                coef, b0 = fast_logit(A[:, cols], self.y[tr], w)
                s[va] = B[:, cols] @ coef + b0
                backwards |= any(c < 0 and f not in SENSITIVE for c, f in zip(coef, sorted(key)))
            self.cache[key] = (s, backwards)
        return self.cache[key]

    def result(self, fields, share=0.0):
        key = (frozenset(fields), share)
        if key not in self.done:
            pred = (fill_with_context(self.scores(fields)[0], self.seats, share, self.context, self.blocked) > 0).astype(int)
            self.done[key] = (pred == self.y).mean(), max_selection_gap(pred, self.dev), fairness_report(pred, self.dev)["min_ratio"]
        return self.done[key]

    def plain_fitness(self, candidates):
        """Accuracy only: how a team would normally use a GA."""
        def f(bits):
            chosen = [c for c, b in zip(candidates, bits) if b]
            return self.result(chosen)[0] - 1e-4 * len(chosen)
        return f

    def design_fitness(self, candidates, fixed=()):
        """Agreement, but only for designs that meet the fairness target and can be explained.
        The last two genes choose the share of context seats. 'fixed' fields are always in: the search
        must not buy fairness by ignoring the marks."""
        def f(bits):
            chosen = [*fixed, *(c for c, b in zip(candidates, bits) if b)]
            if not chosen or self.scores(chosen)[1]:
                return -1.0                      # a better value would lower the score: cannot be explained
            agree, _, ratio = self.result(chosen, SHARES[2 * bits[-2] + bits[-1]])
            return agree - 5 * max(0.0, DEV_TARGET - ratio) - FIELD_COST * len(chosen)
        return f

    def weighted_fitness(self, candidates, lam, fixed=()):
        """The usual alternative: agreement minus lambda times the gap. Kept for the discussion only."""
        def f(bits):
            chosen = [*fixed, *(c for c, b in zip(candidates, bits) if b)]
            if not chosen or self.scores(chosen)[1]:
                return -1.0
            agree, gap, _ = self.result(chosen)
            return agree - lam * gap - FIELD_COST * len(chosen)
        return f


class Hybrid:
    """Rules + proxy check + GA (fields and context share) + logistic regression, with switches for the ablation."""

    def __init__(self, dev, folds, seed=0, hide_sensitive=True, proxy_check=True, use_ga=True, weighted=True, gate=True, context=True, keep_marks=True, lam=None):
        cand = ALLOWED if hide_sensitive else FEATURES
        if proxy_check:
            px = proxy_table(dev)
            cand = [c for c in cand if c not in set(px.loc[px["proxy"], "field"])]
        fixed = MARKS if keep_marks else []
        cand = [c for c in cand if c not in fixed]
        self.fixed, self.candidates, self.gate, self.history = fixed, cand, gate, None
        self.share = 0.0
        if use_ga and lam is None and context:
            bits, self.fit, self.history = run_ga(len(cand) + 2, folds[weighted].design_fitness(cand, fixed), seed=seed)
            self.fields, self.share = [*fixed, *(c for c, b in zip(cand, bits) if b)], SHARES[2 * bits[-2] + bits[-1]]
        elif use_ga:
            bits, self.fit, self.history = run_ga(len(cand), folds[weighted].weighted_fitness(cand, lam or 0, fixed), seed=seed)
            self.fields = [*fixed, *(c for c, b in zip(cand, bits) if b)]
        else:
            self.fields, self.share = [*fixed, *cand], SHARES[-1] if context else 0.0
        self.fit_ranker(dev, weighted)

    def fit_ranker(self, dev, weighted):
        # A missing mark is estimated from the applicant's other marks. It is only a provisional
        # score: every such case also goes to a person.
        self.cols = MARKS + [f for f in self.fields if f not in MARKS]
        self.imp = IterativeImputer(random_state=0, max_iter=10).fit(dev[self.cols])
        X = self.matrix(dev)
        self.mu, self.sd = X.mean(0), X.std(0)
        y = dev["admitted"].to_numpy()
        self.lr = LogisticRegression(max_iter=2000).fit((X - self.mu) / self.sd, y, reweigh(dev, y) if weighted else None)

    def matrix(self, df):
        return self.imp.transform(df[self.cols])[:, [self.cols.index(f) for f in self.fields]]

    def score(self, df):
        return self.lr.decision_function((self.matrix(df) - self.mu) / self.sd)

    def points(self):
        """Score change for one extra mark (or unit) in each field."""
        return dict(zip(self.fields, self.lr.coef_[0] / self.sd))

    def admit(self, df, seats):
        return (self.seat_type(df, seats) > 0).astype(int)

    def seat_type(self, df, seats):
        return fill_with_context(self.score(df), seats, self.share, is_context(df), known_fail(df) if self.gate else None)


def merit_score(df, ref):
    v = df[MARKS].fillna(ref[MARKS].median())
    return sum(w * v[c] for c, w in MERIT.items()).to_numpy()


# ---------------------------------------------------------------- measures
def measure(pred, df):
    r = {"agree_past": (pred == df["admitted"]).mean(), "acc_true": (pred == df["truly_qualified"]).mean(),
         "admit_rate": np.mean(pred)}
    r.update(fairness_report(pred, df))
    r["ratio_disability"] = group_ratio(pred, df["disability"].eq(1).to_numpy())
    return r


def corrupt(df, missing, noise, rng):
    d = df.copy()
    for c in NUMERIC:
        if noise:
            d[c] = d[c] + rng.normal(0, noise * df[c].std(), len(d))
        if missing:
            d.loc[rng.random(len(d)) < missing, c] = np.nan
    return d


# ---------------------------------------------------------------- one dataset
def prepare(seed):
    rng = np.random.default_rng(10_000 + seed)
    original = make_applicants(seed=seed)
    raw, wrong = add_mistakes(original, rng)
    df, n_dup = clean(raw)
    dev, test = train_test_split(df, test_size=0.2, stratify=df["admitted"], random_state=seed)
    return original, raw, wrong, df, n_dup, dev.reset_index(drop=True), test.reset_index(drop=True)


def run_one(seed):
    original, raw, wrong, df, n_dup, dev, test = prepare(seed)
    y, seats = dev["admitted"], int(round(ADMIT_RATE * len(test)))
    folds = {True: Folds(dev, seed, True), False: Folds(dev, seed, False)}
    R = {k: [] for k in ("models", "ablation", "sweep", "search", "robust", "scholar_past", "scholar_ours", "moves", "context", "review", "clean", "proxy")}
    add = lambda t, **kw: R[t].append({"seed": seed, **kw})

    # A. Four approaches as first built: all fields, accuracy only. Plus two reference points.
    models, secs = {}, {}
    for name, kind in (("Symbolic rules", "tree"), ("Neural network", "mlp"), ("Ensemble", "ens")):
        t0 = time.perf_counter()
        m = base_model(kind, seed).fit(dev[FEATURES], y)
        secs[name] = time.perf_counter() - t0
        models[name] = lambda d, m=m: m.predict_proba(d[FEATURES])[:, 1]
        if name == "Symbolic rules":
            tree = m
    t0 = time.perf_counter()
    bits, _, _ = run_ga(len(FEATURES), folds[False].plain_fitness(FEATURES), seed=seed)
    ga_fields = [f for f, b in zip(FEATURES, bits) if b]
    gm = base_model("logit", seed).fit(dev[ga_fields], y)
    secs["Genetic algorithm"] = time.perf_counter() - t0
    models["Genetic algorithm"] = lambda d: gm.predict_proba(d[ga_fields])[:, 1]
    models["Merit formula (no AI)"] = lambda d: merit_score(d, dev)
    preds = {n: fill_seats(f(test), seats, known_fail(test) if "formula" in n else None) for n, f in models.items()}

    t0 = time.perf_counter()
    hy = Hybrid(dev, folds, seed)
    secs["Our hybrid"] = time.perf_counter() - t0
    seat = hy.seat_type(test, seats)
    preds["Our hybrid"] = (seat > 0).astype(int)
    preds["Merit formula + context seats (no AI)"] = (fill_with_context(models["Merit formula (no AI)"](test), seats, hy.share,
                                                                        is_context(test), known_fail(test)) > 0).astype(int)
    preds["Past decisions"] = test["admitted"].to_numpy()
    for n, p in preds.items():
        add("models", model=n, seconds=secs.get(n, 0.0), **measure(p, test))

    # Same fields, same weights, different ranker: is a complex model worth it?
    w = reweigh(dev, y)
    for n, kind in (("Tree", "tree"), ("Neural network", "mlp"), ("Ensemble", "ens")):
        m = base_model(kind, seed, indicator=False)
        kw = {} if kind == "mlp" else {m.steps[-1][0] + "__sample_weight": w}
        m.fit(dev[hy.fields], y, **kw)
        add("models", model=f"{n} on our fields", seconds=0.0,
            **measure((fill_with_context(m.predict_proba(test[hy.fields])[:, 1], seats, hy.share, is_context(test), known_fail(test)) > 0).astype(int), test))

    # B. Ablation: take one safeguard away at a time.
    full = measure(preds["Our hybrid"], test)
    add("ablation", version="Full design", changed=0, **full)
    for n, kw in (("Sensitive fields allowed", dict(hide_sensitive=False)), ("No proxy check", dict(proxy_check=False)),
                  ("No GA (every field that passed, largest share)", dict(use_ga=False)), ("No context seats", dict(context=False)),
                  ("No reweighing", dict(weighted=False)), ("No eligibility rule", dict(gate=False)),
                  ("No safeguard at all", dict(hide_sensitive=False, proxy_check=False, context=False, weighted=False, gate=False, keep_marks=False))):
        p = Hybrid(dev, folds, **{"seed": seed, **kw}).admit(test, seats)
        add("ablation", version=n, changed=int((p != preds["Our hybrid"]).sum()), **measure(p, test))

    # What happens if fairness is bought with a penalty weight instead of context seats.
    for x in LAMBDAS:
        h = Hybrid(dev, folds, seed, lam=x, keep_marks=False)
        add("sweep", lam=x, n_fields=len(h.fields), marks_used=len(set(h.fields) & set(MARKS)), **measure(h.admit(test, seats), test))
    # And how the result moves with the share of context seats, our fields unchanged.
    for x in SHARES + [0.20]:
        p = (fill_with_context(hy.score(test), seats, x, is_context(test), known_fail(test)) > 0).astype(int)
        add("sweep", share=x, **measure(p, test))
    # Did the GA find the best design there is? Small enough here to check every possibility.
    fn, n = folds[True].design_fitness(hy.candidates, hy.fixed), len(hy.candidates) + 2
    top = exhaustive(n, fn)
    add("search", n_candidates=len(hy.candidates), candidates=" ".join(hy.candidates), fields=" ".join(hy.fields), share=hy.share,
        dev_ratio=folds[True].result(hy.fields, hy.share)[2], designs=2 ** n - 1, ga_is_best=abs(hy.fit - top) < 1e-9,
        hill_is_best=abs(hill_climb(n, fn, seed)[1] - top) < 1e-9)

    # C. Who gained and who lost a place, compared with the ensemble.
    low, rural = test["income_band"].eq(0).to_numpy(), test["rural"].eq(1).to_numpy()
    q, dis = test["truly_qualified"].eq(1).to_numpy(), low | rural
    old, new = preds["Ensemble"] == 1, preds["Our hybrid"] == 1
    for what, m in (("gained", new & ~old), ("lost", old & ~new)):
        for grp, g in (("low-income or rural", dis), ("others", ~dis)):
            add("moves", move=what, group=grp, qualified=int((m & g & q).sum()), not_qualified=int((m & g & ~q).sum()))

    # Context seats: who got them, and who would have had the seat otherwise.
    plain = fill_seats(hy.score(test), seats, known_fail(test)) == 1
    add("context", share=hy.share, seats=int((seat == 2).sum()), changed=int((new & ~plain).sum()), in_qualified=int((new & ~plain & q).sum()),
        out_qualified=int((plain & ~new & q).sum()), points_below=float((np.sort(hy.score(test)[plain])[0] - hy.score(test)[new].min()) / hy.points().get("hssc_pct", np.nan)))

    # D. Human review load.
    s = hy.score(test)
    cut = np.sort(s[seat == 1])[0]            # last open seat
    rank = np.empty(len(s), int)
    rank[np.argsort(-s)] = np.arange(len(s))
    used = list(dict.fromkeys(MARKS + hy.fields))
    miss = test[used].isna().any(axis=1).to_numpy()
    near = np.abs(rank - seats) < 0.05 * len(s)
    odd = test["inconsistent"].to_numpy()
    ctx = seat == 2
    fullrev = miss | near | odd | ctx
    sample = np.zeros(len(s), bool)
    rest = np.flatnonzero(~fullrev)
    sample[np.random.default_rng(seed).choice(rest, int(round(0.1 * len(rest))), replace=False)] = True
    a, b = fullrev | sample, ~new & ~(fullrev | sample)
    add("review", missing=miss.mean(), near=near.mean(), inconsistent=odd.mean(), context=ctx.mean(), flagged=fullrev.mean(), sample=sample.mean(),
        full_review=a.mean(), rejection_check=b.mean(), signoff=(~a & ~b).mean(), rule_fail=known_fail(test).mean(),
        flagged_disadv=fullrev[dis].mean(), flagged_others=fullrev[~dis].mean(),
        hours_per_1000=(a.mean() * 15 + b.mean() * 3 + (~a & ~b).mean() * 1) * 1000 / 60)

    # E. Robustness: damage the test data and see how much agreement is lost.
    rng = np.random.default_rng(seed)
    everyone = {**models, "Our hybrid": hy.score}
    for kind, lv in [("clean", 0)] + [("missing", x) for x in (0.1, 0.2, 0.3, 0.4)] + [("noise", x) for x in (0.25, 0.5, 0.75, 1.0)]:
        d = corrupt(test, lv if kind == "missing" else 0, lv if kind == "noise" else 0, rng)
        for n, f in everyone.items():
            block = known_fail(d) if n in ("Our hybrid", "Merit formula (no AI)") else None
            p = (fill_with_context(f(d), seats, hy.share if n == "Our hybrid" else 0, is_context(d), block) > 0).astype(int)
            add("robust", kind=kind, level=lv, model=n, agree_past=(p == test["admitted"]).mean(), acc_true=(p == test["truly_qualified"]).mean())

    # F. Scholarships. First: can each approach predict the rare past awards?
    ys, k = dev["scholarship"], int(round(SCHOLARSHIP_RATE * len(test)))
    s_scores = {}
    for n, kind, cw in (("Symbolic rules", "tree", "balanced"), ("Neural network", "mlp", None), ("Genetic algorithm", "logit", "balanced"),
                        ("Ensemble", "ens", "balanced"), ("Ensemble, no class weights", "ens", None)):
        cols = ga_fields if n == "Genetic algorithm" else FEATURES
        p = base_model(kind, seed, cw).fit(dev[cols], ys).predict_proba(test[cols])[:, 1]
        top, s_scores[n] = fill_seats(p, k), p
        add("scholar_past", model=n, pr_auc=average_precision_score(test["scholarship"], p), hit_rate=test["scholarship"][top == 1].mean(),
            recall_at_half=((p >= 0.5) & (test["scholarship"] == 1)).sum() / test["scholarship"].sum())
    # Second: our two-fund rules, compared with past awards and with copying them.
    truly_low = (test["true_income_k"] <= 60).to_numpy()
    ours = award(test, new, s, k, "true_income_k")           # every missing income has been proved
    strict = award(test, new, s, k)                          # a missing income counts as "no"
    for n, aw in (("Past awards", test["scholarship"].to_numpy()), ("Copying the past (ensemble)", fill_seats(s_scores["Ensemble"], k)),
                  ("Our two-fund rules", (ours > 0).astype(int)), ("Ours, if missing income = refusal", (strict > 0).astype(int))):
        g = aw == 1
        add("scholar_ours", system=n, awards=int(g.sum()), qualified=q[g].mean(), low_income=truly_low[g].mean(), rural=rural[g].mean(),
            ratio_rural=group_ratio(aw, rural), ratio_gender=group_ratio(aw, test["female"].eq(1).to_numpy()),
            both=(q & truly_low)[g].mean(), not_admitted=int((g & ~new).sum()))
    add("scholar_ours", system="__income", awards=int((new & truly_low).sum()), qualified=float((ours == 1).sum()),
        low_income=float((new & truly_low & test["monthly_income_k"].isna().to_numpy()).sum()), rural=float(((ours == 1) & (strict == 0)).sum()))

    # G. Cleaning: how many planted mistakes were caught?
    got = df.set_index("applicant_id")["inconsistent"].reindex(original["applicant_id"]).to_numpy()
    anyw = wrong.any(axis=1).to_numpy()
    add("clean", duplicates_added=len(raw) - len(original), duplicates_removed=n_dup, **{f"n_{c}": int(wrong[c].sum()) for c in wrong},
        **{f"caught_{c}": got[wrong[c].to_numpy()].mean() for c in wrong}, false_alarm=got[~anyw].mean())
    R["proxy"] = [{"seed": seed, **r} for r in proxy_table(dev).to_dict("records")]
    for r in R["models"]:
        if r["model"] == "Our hybrid":
            r["fields"] = " ".join(hy.fields)
        if r["model"] == "Genetic algorithm":
            r["fields"] = " ".join(ga_fields)

    checks = {"seats": all(int(p.sum()) == seats for n, p in preds.items() if n != "Past decisions"),
              "marks_always_used": set(MARKS) <= set(hy.fields), "no_sensitive": not set(hy.fields) & set(SENSITIVE), "marks_never_hurt": all(v > 0 for v in hy.points().values()),
              "context_share_within_cap": hy.share <= max(SHARES), "context_seats_only_for_context": bool(is_context(test)[seat == 2].all()),
              "ga_found_best": R["search"][0]["ga_is_best"], "awards_within_budget": int((ours > 0).sum()) <= k, "awards_only_admitted": not ((ours > 0) & ~new).any()}
    extra = worked_examples(hy, test, new, seat, cut, tree, dev, ours) if seed == MAIN else None
    return R, checks, extra


# ---------------------------------------------------------------- worked examples (one dataset)
def worked_examples(hy, test, new, seat, cut, tree, dev, ours):
    s, X = hy.score(test), hy.matrix(test)
    typical = np.median(hy.matrix(dev), 0)
    base = float(((typical - hy.mu) / hy.sd) @ hy.lr.coef_[0] + hy.lr.intercept_[0])
    contrib = (X - typical) / hy.sd * hy.lr.coef_[0]
    full = ~test[hy.fields].isna().any(axis=1).to_numpy() & ~test["inconsistent"].to_numpy() & test["monthly_income_k"].notna().to_numpy()
    q, low = test["truly_qualified"].eq(1).to_numpy(), test["income_band"].eq(0).to_numpy()
    near = np.flatnonzero(full & ~new & q & (s < cut) & (seat == 0) & ~known_fail(test))
    i = near[np.argsort(-s[near])[len(near) // 4]]
    pts = hy.points()

    def card(j):
        f = facts_for(test.iloc[j])
        if seat[j] == 1:
            f.add("RankWithinSeats")
        if seat[j] == 2:
            f |= {"ContextProved", "RankWithinContextSeats"}
        if ours[j] == 1:
            f.add("RankWithinNeedAwards")
        if ours[j] == 2:
            f.add("RankWithinMeritAwards")
        known, trace = forward_chain(f)
        return f, known, trace

    def context_card():
        c = np.flatnonzero(full & (seat == 2))
        if not len(c):
            return None
        fc, _, tc = card(c[0])
        return {"values": {k: float(test.iloc[c[0]][k]) for k in MARKS}, "score": float(s[c[0]]), "facts": sorted(fc), "trace": tc}

    f, _, trace = card(i)
    ok, need = backward_chain("RecommendAdmission", f)
    j = int(np.flatnonzero(full & new & (ours == 1))[0])
    fj, _, tj = card(j)
    r = int(np.flatnonzero(known_fail(test) & full)[0])
    fr, _, _ = card(r)
    return {
        "refused_near_cutoff": {
            "values": {c: float(v) for c, v in zip(hy.fields, X[i])}, "typical": {c: float(v) for c, v in zip(hy.fields, typical)},
            "score": float(s[i]), "typical_score": base, "cut_off": float(cut), "contributions": {c: float(v) for c, v in zip(hy.fields, contrib[i])},
            "adds_up": bool(abs(base + contrib[i].sum() - s[i]) < 1e-9), "extra_marks_needed": {c: float((cut - s[i]) / p) for c, p in pts.items()},
            "rank": int((s > s[i]).sum() + 1), "facts": sorted(f), "trace": trace, "proved": ok, "missing_facts": need},
        "context_seat": context_card(),
        "need_award": {"values": {c: float(test.iloc[j][c]) for c in MARKS + ["monthly_income_k"]}, "facts": sorted(fj), "trace": tj},
        "fails_rule": {"values": {c: float(test.iloc[r][c]) for c in MARKS}, "facts": sorted(fr), "missing_facts": backward_chain("Eligible", fr)[1]},
        "points_per_unit": {k: float(v) for k, v in pts.items()}, "intercept": float(hy.lr.intercept_[0] - (hy.mu / hy.sd) @ hy.lr.coef_[0]),
        "fields": hy.fields, "share": hy.share, "ga_history": hy.history,
        "tree": export_text(tree[-1], feature_names=list(tree[0].get_feature_names_out(FEATURES)), decimals=1), "tree_leaves": int(tree[-1].get_n_leaves()),
    }


# ---------------------------------------------------------------- main
def main():
    OUT.mkdir(exist_ok=True)
    t0 = time.perf_counter()
    pool = Parallel(n_jobs=min(8, os.cpu_count()))
    done = pool(delayed(run_one)(s) for s in SEEDS)
    for k in done[0][0]:
        pd.DataFrame([r for R, _, _ in done for r in R[k]]).to_csv(OUT / f"{k}.csv", index=False)
    checks = {c: all(ch[c] for _, ch, _ in done) for c in done[0][1]}
    (OUT / "worked_examples.json").write_text(json.dumps({"checks": checks, **done[0][2]}, indent=1, ensure_ascii=False), encoding="utf8")
    make_applicants(seed=MAIN).drop(columns=["applicant_id"]).to_csv(OUT / "applicants_synthetic.csv", index=False)
    print("checks:", checks, f"{time.perf_counter() - t0:.0f}s")


if __name__ == "__main__":
    main()
