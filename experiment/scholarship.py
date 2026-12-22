"""Scholarships: two separate funds, awarded only to applicants recommended for admission.

- Need fund (half the awards): rules R4 and R6. Verified family income below the limit,
  then ranked by the admission score.
- Merit fund (the other half): rules R5 and R7. Strong HSSC marks, then ranked by the score.

This is the only place in the system that reads family income, and it never goes back into
the admission score. A missing income is not a refusal: the applicant is asked for proof.
"""
import numpy as np

from rules import INCOME_LIMIT_K, MERIT_HSSC


def award(df, admitted, score, n_awards, income_col="monthly_income_k"):
    admitted = np.asarray(admitted).astype(bool)
    score = np.asarray(score, float)
    out = np.zeros(len(df), int)              # 0 none, 1 need award, 2 merit award
    n_need = n_awards // 2

    def fill(mask, n, code):
        idx = np.flatnonzero(mask & (out == 0))
        out[idx[np.argsort(-score[idx], kind="stable")][:n]] = code
        return min(n, len(idx))

    used = fill(admitted & (df[income_col] <= INCOME_LIMIT_K).to_numpy(), n_need, 1)
    # Unused need awards move to the merit fund, so the budget is always spent.
    fill(admitted & (df["hssc_pct"] >= MERIT_HSSC).to_numpy(), n_awards - used, 2)
    return out
