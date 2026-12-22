"""What if our key assumption is wrong?

The main study assumes that ability is spread the same way in every group. Here that is broken on purpose:
applicants from low-income homes or rural areas get lower average ability. Everything else, including the
design of the hybrid, stays exactly the same.

Run:  .venv\\Scripts\\python experiment\\sensitivity.py
"""
from run_experiment import *  # noqa: F403  (same settings, same functions)

GAPS = [0.0, 0.2, 0.4, 0.6]


def one(seed, gap):
    raw, _ = add_mistakes(make_applicants(seed=seed, ability_gap=gap), np.random.default_rng(10_000 + seed))
    df, _ = clean(raw)
    dev, test = (d.reset_index(drop=True) for d in train_test_split(df, test_size=0.2, stratify=df["admitted"], random_state=seed))
    seats = int(round(ADMIT_RATE * len(test)))
    folds = {True: Folds(dev, seed, True)}
    hy = Hybrid(dev, folds, seed)
    free = Hybrid(dev, folds, seed, keep_marks=False)          # the earlier version: the search may drop marks
    ens = base_model("ens", seed).fit(dev[FEATURES], dev["admitted"])
    preds = {"Ensemble": fill_seats(ens.predict_proba(test[FEATURES])[:, 1], seats), "Our hybrid": hy.admit(test, seats),
             "Hybrid, marks may be dropped": free.admit(test, seats),
             "Hybrid, no context seats": fill_seats(hy.score(test), seats, known_fail(test)),
             "Merit formula (no AI)": fill_seats(merit_score(test, dev), seats, known_fail(test))}
    return [{"seed": seed, "gap": gap, "model": n, "share": hy.share, "dev_ratio": folds[True].result(hy.fields, hy.share)[2], **measure(p, test)} for n, p in preds.items()]


if __name__ == "__main__":
    rows = Parallel(n_jobs=min(8, os.cpu_count()))(delayed(one)(s, g) for g in GAPS for s in SEEDS)
    r = pd.DataFrame([x for q in rows for x in q])
    r.to_csv(OUT / "sensitivity.csv", index=False)
    print(r.groupby(["gap", "model"], sort=False)[["acc_true", "agree_past", "min_ratio", "share", "dev_ratio"]].mean().round(3).to_string())
