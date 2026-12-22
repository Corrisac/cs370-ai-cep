"""Second study: the same method on real students (Portugal, UCI dataset 697).

The question is different from the synthetic study, because everyone here was already admitted.
We ask: if we had to pick 35% of these students using only what was known when they applied,
how many of those picked went on to graduate, and which groups would be left out?

- Outcome: graduated or dropped out. Students still enrolled are left out: their outcome is unknown.
- Anything recorded after entry (semester grades, fees, debts, scholarship) is not used: it would leak the answer.
- There is no family income. "Neither parent finished secondary school" stands in for it,
  and is also what earns a context seat here.

Run:  .venv\\Scripts\\python experiment\\real_study.py
"""
from pathlib import Path

from run_experiment import DEV_TARGET, FIELD_COST, OUT, PROXY_LIMIT, SHARES, base_model, fast_logit, fill_seats, fill_with_context  # sets one thread per process

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.model_selection import StratifiedKFold, train_test_split

from ga import run_ga

SEATS, SPLITS = 0.35, range(200, 220)     # splits 0-19 and 100-119 were used while building this script
GRADES = ["admission_grade", "school_grade"]  # like the marks in the main study, always used by the hybrid
GRADES = ["admission_grade", "school_grade"]
OPEN = GRADES + ["choice_order", "evening", "first_phase", "over23_route", "transfer", "prior_degree"]
SENSITIVE = ["male", "age", "married", "parents_low", "moved_home", "international", "special_needs"]
GROUPS = {"parents": "parents_low", "gender": "male", "over23": "older"}
FINISHED = {1, 2, 3, 4, 5, 6, 18, 20, 22, 31, 33, 39, 40, 41, 42, 43, 44}   # codes for completed secondary school or more
UNKNOWN = 34


def load():
    d = pd.read_csv(Path(__file__).parent / "real_data" / "data.csv", sep=";", encoding="utf-8-sig")
    d.columns = d.columns.str.strip()
    n_all = len(d)
    d = d[d["Target"] != "Enrolled"].reset_index(drop=True)
    mum, dad, mode = d["Mother's qualification"], d["Father's qualification"], d["Application mode"]
    x = pd.DataFrame({
        "admission_grade": d["Admission grade"], "school_grade": d["Previous qualification (grade)"],
        "choice_order": d["Application order"], "evening": 1 - d["Daytime/evening attendance"],
        "first_phase": mode.eq(1), "over23_route": mode.eq(39), "transfer": mode.isin([42, 43, 51, 57]),
        "prior_degree": d["Previous qualification"].isin([2, 3, 4, 5, 40, 43]),
        "male": d["Gender"], "age": d["Age at enrollment"], "married": d["Marital status"].isin([2, 5]),
        "parents_low": ~mum.isin(FINISHED) & ~dad.isin(FINISHED) & ~(mum.eq(UNKNOWN) & dad.eq(UNKNOWN)),
        "moved_home": d["Displaced"], "international": d["International"], "special_needs": d["Educational special needs"],
        "older": d["Age at enrollment"] > 23, "graduated": d["Target"].eq("Graduate"),
    }).astype(float)
    return x, n_all


def ratios(pick, df):
    out = {}
    for g, c in GROUPS.items():
        m = df[c].to_numpy() == 1
        out[f"ratio_{g}"] = pick[m].mean() / pick[~m].mean()
        good = df["graduated"].to_numpy() == 1
        out[f"found_gap_{g}"] = pick[good & ~m].mean() - pick[good & m].mean()
    return out


def proxies(dev):
    X = np.c_[np.ones(len(dev)), dev[GRADES]]
    left = lambda v: v - X @ np.linalg.lstsq(X, v, rcond=None)[0]
    rows = []
    for f in OPEN[2:]:
        a = {g: np.corrcoef(left(dev[f].to_numpy()), left(dev[c].to_numpy()))[0, 1] for g, c in GROUPS.items()}
        rows.append({"field": f, **a, "proxy": max(map(abs, a.values())) > PROXY_LIMIT})
    return pd.DataFrame(rows)


def reweigh(df):
    g, y = (df["parents_low"] * 2 + df["male"]).to_numpy(), df["graduated"].to_numpy()
    w = np.ones(len(df))
    for gv in np.unique(g):
        for yv in (0, 1):
            m = (g == gv) & (y == yv)
            w[m] = (g == gv).mean() * (y == yv).mean() / m.mean()
    return w


def search(dev, fields, fair, seed):
    """GA over the fields. fair=False: accuracy only. fair=True: the same goal as in the main study, with the
    share of context seats as two extra genes."""
    y, cache = dev["graduated"].to_numpy(), {}
    seats, ctx = int(round(SEATS * len(dev))), dev["parents_low"].to_numpy() == 1
    parts = []
    for tr, va in StratifiedKFold(4, shuffle=True, random_state=seed).split(dev, y):
        A = dev.iloc[tr][fields].to_numpy()
        mu, sd = A.mean(0), A.std(0) + 1e-9
        parts.append((tr, va, (A - mu) / sd, (dev.iloc[va][fields].to_numpy() - mu) / sd, reweigh(dev.iloc[tr]) if fair else None))

    def scores(bits):
        if bits not in cache:
            c, s, back = np.flatnonzero(bits), np.empty(len(dev)), False
            for tr, va, A, B, w in parts:
                b, b0 = fast_logit(A[:, c], y[tr], w)
                s[va] = B[:, c] @ b + b0
                back |= bool((b < 0).any())
            cache[bits] = s, back
        return cache[bits]

    def fit(bits):
        own = bits[:len(fields)]
        if fair:
            own = tuple(int(b or f in GRADES) for b, f in zip(own, fields))
        if not any(own):
            return -1.0
        s, back = scores(own)
        if not fair:
            p = fill_seats(s, seats)
            return (p == y).mean() - 1e-4 * sum(own)
        if back:
            return -1.0
        p = (fill_with_context(s, seats, SHARES[2 * bits[-2] + bits[-1]], ctx) > 0).astype(int)
        worst = min(min(q, 1 / q) if q else 0 for q in (p[dev[c] == 1].mean() / max(p[dev[c] == 0].mean(), 1e-9) for c in GROUPS.values()))
        return (p == y).mean() - 5 * max(0.0, DEV_TARGET - worst) - FIELD_COST * sum(own)

    bits, _, _ = run_ga(len(fields) + (2 if fair else 0), fit, seed=seed)
    return [f for f, b in zip(fields, bits) if b or (fair and f in GRADES)], SHARES[2 * bits[-2] + bits[-1]] if fair else 0.0


def logit_score(dev, test, fields, weighted):
    mu, sd = dev[fields].mean(), dev[fields].std() + 1e-9
    b, b0 = fast_logit(((dev[fields] - mu) / sd).to_numpy(), dev["graduated"].to_numpy(), reweigh(dev) if weighted else None)
    return ((test[fields] - mu) / sd).to_numpy() @ b + b0


def one(seed):
    x, _ = load()
    dev, test = train_test_split(x, test_size=0.2, stratify=x["graduated"], random_state=seed)
    dev, test = dev.reset_index(drop=True), test.reset_index(drop=True)
    y, every, seats = dev["graduated"], OPEN + SENSITIVE, int(round(SEATS * len(test)))
    s, used = {}, {}
    for n, k in (("Symbolic rules", "tree"), ("Neural network", "mlp"), ("Ensemble", "ens")):
        s[n] = base_model(k, seed).fit(dev[every], y).predict_proba(test[every])[:, 1]
    used["Genetic algorithm"], _ = search(dev, every, False, seed)
    s["Genetic algorithm"] = logit_score(dev, test, used["Genetic algorithm"], False)
    px = proxies(dev)
    cand = [f for f in OPEN if f not in set(px.loc[px["proxy"], "field"])]
    used["Our hybrid"], share = search(dev, cand, True, seed)
    s["Our hybrid"] = logit_score(dev, test, used["Our hybrid"], True)
    s["Ensemble on our fields"] = base_model("ens", seed).fit(dev[used["Our hybrid"]], y).predict_proba(test[used["Our hybrid"]])[:, 1]
    s["Admission grade only (no AI)"] = test["admission_grade"].to_numpy()
    s["Random pick"] = np.random.default_rng(seed).random(len(test))
    rows = []
    for n, v in s.items():
        p = (fill_with_context(v, seats, share if n.endswith("hybrid") or n.endswith("our fields") else 0, test["parents_low"].to_numpy() == 1) > 0).astype(int)
        rows.append({"seed": seed, "model": n, "graduated": test["graduated"][p == 1].mean(), "accuracy": (p == test["graduated"]).mean(), "share": share if n == "Our hybrid" else 0.0, "fields": " ".join(used.get(n, [])), **ratios(p, test)})
    return rows, px.assign(seed=seed)


if __name__ == "__main__":
    x, n_all = load()
    print(f"{n_all} students, {len(x)} with a known outcome, {x.graduated.mean():.1%} graduated")
    for c in GROUPS.values():
        print(c, f"share {x[c].mean():.1%}  graduated {x[x[c] == 1].graduated.mean():.1%} vs {x[x[c] == 0].graduated.mean():.1%}  admission grade {x[x[c] == 1].admission_grade.mean():.1f} vs {x[x[c] == 0].admission_grade.mean():.1f}")
    done = Parallel(n_jobs=4)(delayed(one)(s) for s in SPLITS)
    r = pd.DataFrame([a for rows, _ in done for a in rows])
    r.to_csv(OUT / "real_models.csv", index=False)
    px = pd.concat([p for _, p in done])
    px.to_csv(OUT / "real_proxy.csv", index=False)
    pd.set_option("display.width", 220)
    print(r.groupby("model", sort=False).mean(numeric_only=True).drop(columns="seed").round(3).to_string())
    print("spread of graduated:", r.groupby("model", sort=False)["graduated"].std().round(3).to_dict())
    print(px.groupby("field").mean(numeric_only=True).round(3))
    print(r[r.model == "Our hybrid"].fields.value_counts().to_string())
