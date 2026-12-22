"""Inconsistent records: put realistic mistakes in, then see how many we catch.

Mistakes added (each at a small rate):
- board marks typed as marks out of 1100 instead of a percentage;
- entry test typed as marks out of 200 instead of a percentage;
- impossible values (negative);
- the same applicant submitted twice, with a field left blank in one copy.
"""
import numpy as np
import pandas as pd

MARKS = ["matric_pct", "hssc_pct", "entry_test"]


def add_mistakes(df, rng):
    d = df.copy()
    truth = pd.DataFrame(False, index=d.index, columns=["board", "test200", "impossible"])
    for c in ("matric_pct", "hssc_pct"):
        m = (rng.random(len(d)) < 0.02) & d[c].notna().to_numpy()
        d.loc[m, c] = (d.loc[m, c] * 11).round(0)
        truth.loc[m, "board"] = True
    m = (rng.random(len(d)) < 0.02) & d["entry_test"].notna().to_numpy()
    d.loc[m, "entry_test"] = (d.loc[m, "entry_test"] * 2).round(0)
    truth.loc[m, "test200"] = True
    m = (rng.random(len(d)) < 0.01) & ~truth["board"].to_numpy()
    d.loc[m, "matric_pct"] = -1.0
    truth.loc[m, "impossible"] = True
    copies = d[rng.random(len(d)) < 0.02].copy()
    copies.loc[:, "extracurricular"] = np.nan
    return pd.concat([d, copies], ignore_index=True), truth


def clean(raw):
    """Merge duplicates, repair clear scale mistakes, blank out impossible values.
    Returns the cleaned table with an 'inconsistent' flag (these cases go to a person)."""
    n_dup = int(raw.duplicated("applicant_id").sum())
    order = raw["applicant_id"].drop_duplicates()
    d = raw.groupby("applicant_id", sort=False).first().loc[order].reset_index()  # first non-blank value wins
    flag = np.zeros(len(d), bool)
    for c in ("matric_pct", "hssc_pct"):
        m = (d[c] > 100).to_numpy()
        d.loc[m, c] = (d.loc[m, c] / 11).round(1)
        flag |= m
    m = (d["entry_test"] > 100).to_numpy()
    d.loc[m, "entry_test"] = d.loc[m, "entry_test"] / 2
    flag |= m
    for c in MARKS:
        m = ((d[c] < 0) | (d[c] > 100)).to_numpy()
        d.loc[m, c] = np.nan
        flag |= m
    # Cross-check: a test score far above what the board marks suggest may be on the wrong scale.
    both = d[["hssc_pct", "matric_pct", "entry_test"]].notna().all(axis=1).to_numpy()
    X = np.c_[np.ones(both.sum()), d.loc[both, ["matric_pct", "hssc_pct"]]]
    beta, *_ = np.linalg.lstsq(X, d.loc[both, "entry_test"], rcond=None)
    res = d.loc[both, "entry_test"].to_numpy() - X @ beta
    sd = 1.4826 * np.median(np.abs(res - np.median(res)))
    odd = np.zeros(len(d), bool)
    odd[np.flatnonzero(both)[res > 3 * sd]] = True
    d["inconsistent"] = flag | odd
    return d, n_dup
