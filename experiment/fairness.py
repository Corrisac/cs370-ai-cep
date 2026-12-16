"""Group fairness metrics.

Each gap is (advantaged group rate) - (disadvantaged group rate), so a
positive number means the disadvantaged group is treated worse.

- Selection-rate gap (demographic parity): difference in admit rates.
- Equal-opportunity gap: difference in admit rates among the truly
  qualified only. We can measure this because the data is synthetic.
"""
import numpy as np

# name -> (column, value marking the disadvantaged group)
GROUPS = {"income": ("income_band", 0), "rural": ("rural", 1), "gender": ("female", 1)}


def _masks(df):
    return {g: (df[col].to_numpy() == val) for g, (col, val) in GROUPS.items()}


def selection_gaps(pred, df):
    pred = np.asarray(pred)
    return {g: pred[~m].mean() - pred[m].mean() for g, m in _masks(df).items()}


def max_selection_gap(pred, df):
    return max(abs(v) for v in selection_gaps(pred, df).values())


def fairness_report(pred, df):
    pred = np.asarray(pred)
    q = df["truly_qualified"].to_numpy() == 1
    out = {}
    for g, m in _masks(df).items():
        out[f"sel_gap_{g}"] = pred[~m].mean() - pred[m].mean()
        out[f"eo_gap_{g}"] = pred[~m & q].mean() - pred[m & q].mean()
    out["max_sel_gap"] = max(abs(out[f"sel_gap_{g}"]) for g in GROUPS)
    return out


def selection_rates(pred, df):
    pred = np.asarray(pred)
    return {g: (pred[~m].mean(), pred[m].mean()) for g, m in _masks(df).items()}
