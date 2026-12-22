"""Symbolic part of the system: a small knowledge base of definite clauses.

A clause is (rule id, premises, conclusion): IF all premises THEN conclusion.
- forward_chain: start from the known facts and fire rules until nothing new appears.
- backward_chain: start from a goal and look for a proof; if none exists, say which
  facts were missing. This is how the system explains a rule-based refusal.
"""
import pandas as pd

MIN_MARKS = 60.0          # NUST: at least 60% in both SSC (matric) and HSSC
INCOME_LIMIT_K = 60.0     # policy value for this study: family income in thousand PKR a month
MERIT_HSSC = 80.0         # policy value for this study

KB = [
    ("R1", ["MatricMet", "HsscMet"], "Eligible"),
    ("R2", ["Eligible", "RankWithinSeats"], "RecommendAdmission"),
    ("R3", ["Eligible", "ContextProved", "RankWithinContextSeats"], "RecommendAdmission"),
    ("R4", ["RecommendAdmission", "IncomeVerified", "IncomeBelowLimit"], "NeedEligible"),
    ("R5", ["RecommendAdmission", "HsscStrong"], "MeritEligible"),
    ("R6", ["NeedEligible", "RankWithinNeedAwards"], "RecommendNeedAward"),
    ("R7", ["MeritEligible", "RankWithinMeritAwards"], "RecommendMeritAward"),
    ("R8", ["MarkMissing"], "FullHumanReview"),
    ("R9", ["RecordInconsistent"], "FullHumanReview"),
    ("R10", ["NearCutOff"], "FullHumanReview"),
    ("R11", ["RankWithinContextSeats"], "FullHumanReview"),
    ("R12", ["RecommendAdmission", "IncomeMissing"], "AskForIncomeProof"),
]


def facts_for(a):
    """Turn one applicant (a dict or row) into the set of facts known to be true."""
    f = set()
    if pd.notna(a["matric_pct"]) and a["matric_pct"] >= MIN_MARKS:
        f.add("MatricMet")
    if pd.notna(a["hssc_pct"]):
        if a["hssc_pct"] >= MIN_MARKS:
            f.add("HsscMet")
        if a["hssc_pct"] >= MERIT_HSSC:
            f.add("HsscStrong")
    if any(pd.isna(a[c]) for c in ("matric_pct", "hssc_pct", "entry_test")):
        f.add("MarkMissing")
    if "monthly_income_k" in a:
        if pd.isna(a["monthly_income_k"]):
            f.add("IncomeMissing")
        else:
            f.add("IncomeVerified")
            if a["monthly_income_k"] <= INCOME_LIMIT_K:
                f.add("IncomeBelowLimit")
    return f


def forward_chain(facts, kb=KB):
    """Return every fact that follows, plus the order in which rules fired."""
    known, trace, changed = set(facts), [], True
    while changed:
        changed = False
        for rid, premises, conclusion in kb:
            if conclusion not in known and all(p in known for p in premises):
                known.add(conclusion)
                trace.append((rid, premises, conclusion))
                changed = True
    return known, trace


def backward_chain(goal, facts, kb=KB):
    """Return (proved, list of base facts that would still be needed)."""
    if goal in facts:
        return True, []
    options = [r for r in kb if r[2] == goal]
    if not options:
        return False, [goal]
    best = None
    for _, premises, _ in options:
        missing = []
        for p in premises:
            ok, need = backward_chain(p, facts, kb)
            if not ok:
                missing += need
        if not missing:
            return True, []
        if best is None or len(missing) < len(best):
            best = missing
    return False, best


def known_fail(df):
    """Applicants with a KNOWN mark below the minimum. A missing mark is not a fail."""
    return ((df["matric_pct"] < MIN_MARKS) | (df["hssc_pct"] < MIN_MARKS)).to_numpy()
