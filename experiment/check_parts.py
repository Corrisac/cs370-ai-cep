"""Quick checks for the hand-written parts. Run: .venv\\Scripts\\python experiment\\check_parts.py"""
import numpy as np

from cleaning import add_mistakes, clean
from data import make_applicants
from rules import backward_chain, facts_for, forward_chain, known_fail
from scholarship import award

# rules
a = dict(matric_pct=71, hssc_pct=66, entry_test=60, monthly_income_k=45)
f = facts_for(a) | {"RankWithinSeats", "RankWithinNeedAwards"}
known, trace = forward_chain(f)
assert [t[0] for t in trace] == ["R1", "R2", "R4", "R6"], trace
assert backward_chain("RecommendNeedAward", f) == (True, [])
assert backward_chain("Eligible", facts_for({**a, "hssc_pct": 55})) == (False, ["HsscMet"])
assert "FullHumanReview" in forward_chain(facts_for({**a, "hssc_pct": np.nan}))[0]

# the rule engine and the fast table version must agree on who is eligible
df = make_applicants(seed=7)
known_marks = df[["matric_pct", "hssc_pct"]].notna().all(axis=1).to_numpy()
engine = np.array(["Eligible" in forward_chain(facts_for(r))[0] for r in df.to_dict("records")])
assert (engine == ~known_fail(df))[known_marks].all()

# cleaning gives back one row per applicant, in range, with the planted board-mark errors repaired
raw, wrong = add_mistakes(df, np.random.default_rng(1))
c, dup = clean(raw)
assert len(c) == len(df) and dup == len(raw) - len(df)
m = wrong["board"].to_numpy() & df["matric_pct"].notna().to_numpy() & df["hssc_pct"].notna().to_numpy()
assert np.allclose(c["matric_pct"][m], df["matric_pct"][m], atol=0.11) and np.allclose(c["hssc_pct"][m], df["hssc_pct"][m], atol=0.11)
assert c[["matric_pct", "hssc_pct", "entry_test"]].max().max() <= 100

# scholarships: inside the budget, admitted only, need fund only below the limit
adm = df["admitted"].to_numpy()
aw = award(df, adm, df["entry_test"].fillna(0), 400)
assert (aw > 0).sum() <= 400 and adm[aw > 0].all() and (df["monthly_income_k"][aw == 1] <= 60).all()
print("all checks passed")
