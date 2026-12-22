"""Group fairness metrics.

Each gap is (advantaged group rate) - (disadvantaged group rate), so a
positive number means the disadvantaged group is treated worse.

- Selection-rate gap (demographic parity): difference in admit rates.
- Equal-opportunity gap: difference in admit rates among the truly
  qualified only. We can measure this because the data is synthetic.
- Selection-rate ratio (four-fifths rule): the lower group's admit rate
  divided by the higher group's. Below 0.80 signals adverse impact.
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
        a, b = pred[~m].mean(), pred[m].mean()
        out[f"ratio_{g}"] = min(a, b) / max(a, b)
    out["max_sel_gap"] = max(abs(out[f"sel_gap_{g}"]) for g in GROUPS)
    out["min_ratio"] = min(out[f"ratio_{g}"] for g in GROUPS)
    return out


def group_ratio(pred, mask):
    """Admit rate of the marked group divided by everyone else's."""
    pred = np.asarray(pred)
    return pred[mask].mean() / pred[~mask].mean()


def selection_rates(pred, df):
    pred = np.asarray(pred)
    return {g: (pred[~m].mean(), pred[m].mean()) for g, m in _masks(df).items()}
