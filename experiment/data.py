"""Synthetic applicant data for the CEP experiment.

No real people. The generator encodes three facts we want to study:

1. True potential ("ability") is spread the same way in every group.
   This is the study's key assumption: talent does not depend on gender,
   region or income.
2. Measured scores are lower for low-income and rural applicants
   (fewer resources, weaker schools). This is measurement bias.
3. Past committee decisions add a direct penalty against low-income,
   rural and female applicants. This is historical (label) bias.

Because the data is synthetic we also know who is "truly qualified"
(top 35% by ability), which real data never tells us.
"""
import numpy as np
import pandas as pd

ADMIT_RATE = 0.35
SCHOLARSHIP_RATE = 0.08

# Columns the models may use as input.
FEATURES = [
    "matric_pct", "hssc_pct", "entry_test", "essay_score", "english_score",
    "reference_score", "extracurricular", "sports", "volunteer_hours",
    "private_school", "age", "gap_year", "disability", "first_gen",
    "female", "rural", "income_band", "monthly_income_k",
]
# Attributes that must not drive an admission decision.
SENSITIVE = ["female", "rural", "income_band", "monthly_income_k", "disability", "age"]


def _z(x):
    return (x - np.nanmean(x)) / np.nanstd(x)


def make_applicants(n=5000, seed=42, ability_gap=0.0):
    """ability_gap > 0 breaks assumption 1 on purpose: low-income or rural applicants get that much
    lower average ability (in standard deviations). Used only by sensitivity.py."""
    rng = np.random.default_rng(seed)

    female = (rng.random(n) < 0.45).astype(int)
    rural = (rng.random(n) < 0.30).astype(int)
    p_low = np.where(rural == 1, 0.55, 0.26)
    p_high = np.where(rural == 1, 0.08, 0.25)
    u = rng.random(n)
    income_band = np.where(u < p_low, 0, np.where(u < p_low + p_high, 2, 1))  # 0 low, 1 middle, 2 high
    low = (income_band == 0).astype(float)
    high = (income_band == 2).astype(float)

    first_gen = (rng.random(n) < 0.12 + 0.45 * low + 0.10 * rural).astype(int)
    private_school = (rng.random(n) < 0.10 + 0.35 * (income_band == 1) + 0.70 * high - 0.05 * rural).astype(int)
    disability = (rng.random(n) < 0.03).astype(int)
    # Monthly family income in thousand PKR: about 45k, 120k and 365k medians by band.
    log_median = np.array([3.8, 4.8, 5.9])[income_band]
    monthly_income_k = np.round(np.exp(rng.normal(log_median, 0.35)))

    ability = rng.normal(0, 1, n)  # true potential, same distribution for everyone
    ability = ability - ability_gap * ((low == 1) | (rural == 1))
    disadv = 0.7 * low + 0.5 * rural - 0.3 * high  # resource gap that depresses measured scores

    matric_pct = np.clip(75 + 8 * ability - 3.0 * disadv + rng.normal(0, 4, n), 35, 99)
    hssc_pct = np.clip(72 + 9 * ability - 3.5 * disadv + rng.normal(0, 4, n), 35, 99)
    entry_test = np.clip(58 + 13 * ability - 5.0 * disadv + rng.normal(0, 6, n), 0, 100)
    essay_score = np.clip(np.round(6 + 1.2 * ability + 0.4 * private_school + rng.normal(0, 1.5, n)), 1, 10)
    english_score = np.clip(np.round(60 + 8 * ability + 9 * private_school - 4 * rural + rng.normal(0, 7, n)), 0, 100)
    reference_score = np.clip(np.round(6 + 0.8 * ability + 1.2 * private_school + rng.normal(0, 1.2, n)), 1, 10)
    extracurricular = np.clip(np.round(3 + 0.9 * ability + 2.0 * high - 1.5 * low - 1.0 * rural + rng.normal(0, 1.2, n)), 0, 10)
    sports = rng.poisson(1.0 + 0.5 * high, n).clip(0, 5)
    volunteer_hours = np.round(rng.gamma(2.0, 15 + 10 * high, n))
    age = rng.choice([17, 18, 19, 20, 21], n, p=[0.10, 0.45, 0.30, 0.10, 0.05])
    gap_year = (rng.random(n) < 0.08 + 0.10 * low).astype(int)

    df = pd.DataFrame(dict(
        matric_pct=matric_pct.round(1), hssc_pct=hssc_pct.round(1), entry_test=entry_test.round(1),
        essay_score=essay_score, english_score=english_score, reference_score=reference_score,
        extracurricular=extracurricular, sports=sports, volunteer_hours=volunteer_hours,
        private_school=private_school, age=age, gap_year=gap_year, disability=disability,
        first_gen=first_gen, female=female, rural=rural, income_band=income_band,
        monthly_income_k=monthly_income_k,
    ))

    # Ground truth we would never see in real life.
    df["truly_qualified"] = (ability >= np.quantile(ability, 1 - ADMIT_RATE)).astype(int)

    # Past committee decisions: a fair-looking merit score plus direct bias.
    merit = (0.35 * _z(hssc_pct) + 0.35 * _z(entry_test) + 0.15 * _z(matric_pct)
             + 0.15 * _z(extracurricular) + 0.15 * _z(reference_score) + 0.10 * private_school)
    hist = merit - 0.25 * low - 0.20 * rural - 0.12 * female + rng.normal(0, 0.30, n)
    df["admitted"] = (hist >= np.quantile(hist, 1 - ADMIT_RATE)).astype(int)

    # Past scholarships: mostly merit, some need, only among admitted (rare class).
    sch = 0.6 * _z(entry_test) + 0.6 * _z(hssc_pct) + 0.5 * low + rng.normal(0, 0.35, n)
    sch = np.where(df["admitted"] == 1, sch, -np.inf)
    k = int(SCHOLARSHIP_RATE * n)
    df["scholarship"] = 0
    df.loc[np.argsort(-sch)[:k], "scholarship"] = 1

    # Kept only for checking results; no model ever sees these two columns.
    df["true_income_k"] = monthly_income_k
    df.insert(0, "applicant_id", np.arange(n))

    # Missing values: random gaps, and income is left blank more often by low-income applicants.
    for col, rate in [("hssc_pct", 0.08), ("entry_test", 0.05), ("extracurricular", 0.12),
                      ("reference_score", 0.10), ("essay_score", 0.06)]:
        df.loc[rng.random(n) < rate, col] = np.nan
    df.loc[rng.random(n) < np.where(low == 1, 0.20, 0.08), "monthly_income_k"] = np.nan
    return df


if __name__ == "__main__":
    d = make_applicants()
    print(d.describe().T.round(2))
    print("\nadmit rate by income band:\n", d.groupby("income_band")[["admitted", "truly_qualified"]].mean().round(3))
    print("\nby rural:\n", d.groupby("rural")[["admitted", "truly_qualified"]].mean().round(3))
    print("\nby female:\n", d.groupby("female")[["admitted", "truly_qualified"]].mean().round(3))
    print("\nscholarship rate", d.scholarship.mean(), "missing %:\n", (d.isna().mean() * 100).round(1)[lambda s: s > 0])
