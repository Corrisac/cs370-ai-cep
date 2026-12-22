"""Collect every number used in the report from experiment/results/ into report/numbers.json.

The report text holds names such as {{h_true}}; build_report.js fills in the values, so no result is typed by hand.
Run after the experiments:  .venv\\Scripts\\python report\\collect_numbers.py
"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "experiment" / "results"
rd = lambda n: pd.read_csv(RES / f"{n}.csv")
p1 = lambda v: f"{v * 100:.1f}"                         # share -> per cent, one decimal
r2 = lambda v: f"{v:.2f}"
sign = lambda v: ("−" if round(v, 1) < 0 else "+" if round(v, 1) > 0 else "") + f"{abs(v):.1f}"
N, T = {}, {}

# ---- main comparison
m = rd("models")
g = m.groupby("model").mean(numeric_only=True)
KEY = {"r": "Symbolic rules", "n": "Neural network", "g": "Genetic algorithm", "e": "Ensemble", "f": "Merit formula (no AI)",
       "c": "Merit formula + context seats (no AI)", "h": "Our hybrid", "p": "Past decisions", "ot": "Tree on our fields",
       "on": "Neural network on our fields", "oe": "Ensemble on our fields"}
for k, name in KEY.items():
    x = g.loc[name]
    N |= {f"{k}_past": p1(x.agree_past), f"{k}_true": p1(x.acc_true), f"{k}_gap": p1(x.max_sel_gap), f"{k}_inc": p1(x.sel_gap_income),
          f"{k}_rur": p1(x.sel_gap_rural), f"{k}_eo": p1(x.eo_gap_income), f"{k}_ratio": r2(x.min_ratio), f"{k}_ri": r2(x.ratio_income),
          f"{k}_rr": r2(x.ratio_rural), f"{k}_rg": r2(x.ratio_gender), f"{k}_rd": r2(x.ratio_disability), f"{k}_sec": f"{x.seconds:.1f}",
          f"{k}_pass": str(int((m[m.model == name].min_ratio >= 0.8).sum()))}
sd = m[m.model == "Our hybrid"]
N |= {"h_true_sd": p1(sd.acc_true.std()), "h_ratio_sd": r2(sd.min_ratio.std()), "h_ratio_lo": r2(sd.min_ratio.min()), "h_ratio_hi": r2(sd.min_ratio.max())}
d = lambda a, b, c: f"{abs(round(g.loc[KEY[a], c] * 100, 1) - round(g.loc[KEY[b], c] * 100, 1)):.1f}"
N |= {"d_he_true": d("h", "e", "acc_true"), "d_he_past": d("h", "e", "agree_past"), "d_hf_true": d("h", "f", "acc_true"), "d_hc_true": d("h", "c", "acc_true")}
N["more_true"] = f"{round(float(N['d_hc_true']) * 10):.0f}"
paired = m.pivot(index="seed", columns="model", values="acc_true")
N["n_beats_formula"] = str(int((paired[KEY["h"]] > paired[KEY["c"]]).sum()))
N["n_beats_ens"] = str(int((paired[KEY["h"]] > paired[KEY["e"]]).sum()))
ga = m[m.model == "Genetic algorithm"].fields.str.split()
N |= {"ga_income": str(sum("income_band" in f for f in ga)), "ga_gender": str(sum("female" in f for f in ga)), "ga_rural": str(sum("rural" in f for f in ga))}
fields = sd.fields.str.split()
N |= {"h_nf": f"{fields.str.len().mean():.1f}", "h_marks_only": str(sum(set(f) <= {"matric_pct", "hssc_pct", "entry_test"} for f in fields)),
      "h_all_marks": str(sum(set(f) == {"matric_pct", "hssc_pct", "entry_test"} for f in fields))}
T["models"] = [[lab, N[f"{k}_past"], N[f"{k}_true"], N[f"{k}_inc"], N[f"{k}_rur"], N[f"{k}_eo"], N[f"{k}_ratio"], N[f"{k}_pass"]] for k, lab in
               (("r", "Symbolic rules (tree)"), ("n", "Neural network"), ("g", "Genetic algorithm"), ("e", "Ensemble"), ("f", "Merit formula, no AI"),
                ("c", "Merit formula + context seats, no AI"), ("h", "**Our hybrid**"))]
T["rankers"] = [[lab, N[f"{k}_past"], N[f"{k}_true"], N[f"{k}_ratio"]] for k, lab in
                (("h", "**Logistic regression (chosen)**"), ("ot", "Decision tree"), ("on", "Neural network"), ("oe", "Ensemble"))]

# ---- ablation
a = rd("ablation").groupby("version", sort=False).mean(numeric_only=True)
names = {"Full design": "**Full design**", "Sensitive fields allowed": "Sensitive fields allowed in", "No proxy check": "No proxy check",
         "No GA (every field that passed, largest share)": "No GA: every allowed field, 15% context seats", "No context seats": "No context seats",
         "No reweighing": "No reweighing", "No eligibility rule": "No eligibility rule", "No safeguard at all": "All safeguards off"}
T["ablation"] = [[names[i], f"{x.changed:.1f}", p1(x.acc_true), r2(x.min_ratio)] for i, x in a.iterrows()]
for k, i in (("ab_noctx", "No context seats"), ("ab_noga", "No GA (every field that passed, largest share)"), ("ab_none", "No safeguard at all"), ("ab_norule", "No eligibility rule")):
    N |= {f"{k}_true": p1(a.loc[i, "acc_true"]), f"{k}_ratio": r2(a.loc[i, "min_ratio"]), f"{k}_ch": f"{a.loc[i, 'changed']:.1f}"}

# ---- sweeps
s = rd("sweep")
l = s[s["lam"].notna()].groupby("lam").mean(numeric_only=True)
for x, k in ((0, "l0"), (1, "l1"), (2, "l2"), (4, "l4")):
    N |= {f"{k}_true": p1(l.loc[x, "acc_true"]), f"{k}_ratio": r2(l.loc[x, "min_ratio"]), f"{k}_marks": f"{l.loc[x, 'marks_used']:.1f}"}
c = s[s["share"].notna()].groupby("share").mean(numeric_only=True)
for x in (0, 0.05, 0.1, 0.15, 0.2):
    N |= {f"s{int(x * 100)}_true": p1(c.loc[x, "acc_true"]), f"s{int(x * 100)}_ratio": r2(c.loc[x, "min_ratio"]), f"s{int(x * 100)}_past": p1(c.loc[x, "agree_past"])}
q = rd("search")
N |= {"ga_best": str(int(q.ga_is_best.sum())), "hill_best": str(int(q.hill_is_best.sum())), "designs_lo": str(q.designs.min()), "designs_hi": str(q.designs.max()),
      "cand_lo": str(q.n_candidates.min()), "cand_hi": str(q.n_candidates.max()), "share10": str(int((q["share"] == 0.10).sum())), "share15": str(int((q["share"] == 0.15).sum())),
      "dev_ratio": r2(q.dev_ratio.mean())}

# ---- who moved, context seats, review
v = rd("moves").groupby(["move", "group"]).mean(numeric_only=True)
for mk, mv in (("in", "gained"), ("out", "lost")):
    for gk, gr in (("dis", "low-income or rural"), ("oth", "others")):
        N |= {f"mv_{mk}_{gk}_q": f"{v.loc[(mv, gr), 'qualified']:.1f}", f"mv_{mk}_{gk}_n": f"{v.loc[(mv, gr), 'not_qualified']:.1f}"}
tot = lambda mv, col: sum(float(N[f"mv_{mv}_{gk}_{col}"]) for gk in ("dis", "oth"))
N |= {"mv_total": f"{tot('in', 'q') + tot('in', 'n'):.1f}", "mv_in_q": f"{tot('in', 'q'):.1f}", "mv_out_q": f"{tot('out', 'q'):.1f}",
      "mv_out_n": f"{tot('out', 'n'):.1f}", "mv_in_n": f"{tot('in', 'n'):.1f}"}
T["moves"] = [["Gained a seat", "Low-income or rural", N["mv_in_dis_q"], N["mv_in_dis_n"]], ["Gained a seat", "Others", N["mv_in_oth_q"], N["mv_in_oth_n"]],
              ["Lost a seat", "Low-income or rural", N["mv_out_dis_q"], N["mv_out_dis_n"]], ["Lost a seat", "Others", N["mv_out_oth_q"], N["mv_out_oth_n"]]]
x = rd("context").mean()
N |= {"cx_seats": f"{x.seats:.1f}", "cx_changed": f"{x.changed:.1f}", "cx_in_q": f"{x.in_qualified:.1f}", "cx_out_q": f"{x.out_qualified:.1f}", "cx_below": f"{x.points_below:.1f}"}
w = rd("review").mean()
for k in ("missing", "near", "inconsistent", "context", "flagged", "sample", "full_review", "rejection_check", "signoff", "rule_fail", "flagged_disadv", "flagged_others"):
    N["rv_" + k] = p1(w[k])
N["rv_hours"] = f"{w.hours_per_1000:.0f}"

# ---- robustness
b = rd("robust").groupby(["kind", "level", "model"]).mean(numeric_only=True)
for k in "rnghef":
    for col, t in (("agree_past", "past"), ("acc_true", "true")):
        v0 = b.loc[("clean", 0, KEY[k]), col] * 100
        for kd, lv, tag in (("missing", 0.4, "miss"), ("noise", 1.0, "noise")):
            v1 = b.loc[(kd, lv, KEY[k]), col] * 100
            N |= {f"{k}_{tag}_{t}": f"{v1:.1f}", f"{k}_{tag}_{t}_d": sign(round(v1, 1) - round(v0, 1))}
T["robust"] = [[lab] + [f"{N[f'{k}_{tag}_{t}']} ({N[f'{k}_{tag}_{t}_d']})" for t in ("past", "true") for tag in ("miss", "noise")] for k, lab in
               (("r", "Symbolic rules"), ("n", "Neural network"), ("g", "Genetic algorithm"), ("e", "Ensemble"), ("h", "**Our hybrid**"))]

# ---- scholarships
z = rd("scholar_past").groupby("model").mean(numeric_only=True)
for k, n in (("r", "Symbolic rules"), ("n", "Neural network"), ("g", "Genetic algorithm"), ("e", "Ensemble"), ("e0", "Ensemble, no class weights")):
    N |= {f"sp_{k}_auc": r2(z.loc[n, "pr_auc"]), f"sp_{k}_hit": p1(z.loc[n, "hit_rate"]), f"sp_{k}_half": p1(z.loc[n, "recall_at_half"])}
o = rd("scholar_ours").groupby("system").mean(numeric_only=True)
rows = (("Past awards", "Past awards"), ("Copying the past (ensemble)", "Ensemble copying past awards"), ("Our two-fund rules", "**Our two-fund rules**"),
        ("Ours, if missing income = refusal", "Ours, if missing income meant refusal"))
T["scholar"] = [[lab, p1(o.loc[n, "qualified"]), p1(o.loc[n, "low_income"]), r2(o.loc[n, "ratio_rural"]), r2(o.loc[n, "ratio_gender"])] for n, lab in rows]
for k, n in (("past", "Past awards"), ("copy", "Copying the past (ensemble)"), ("ours", "Our two-fund rules")):
    N |= {f"so_{k}_q": p1(o.loc[n, "qualified"]), f"so_{k}_low": p1(o.loc[n, "low_income"]), f"so_{k}_rur": r2(o.loc[n, "ratio_rural"]), f"so_{k}_gen": r2(o.loc[n, "ratio_gender"])}
i = o.loc["__income"]
N |= {"so_n": f"{o.loc['Our two-fund rules', 'awards']:.0f}", "so_needy": f"{i.awards:.0f}", "so_need": f"{i.qualified:.0f}", "so_noincome": f"{i.low_income:.0f}", "so_lost": f"{i.rural:.0f}"}

# ---- cleaning and proxies
k = rd("clean").mean()
N |= {"cl_dup": f"{k.duplicates_removed:.0f}", "cl_board": p1(k.caught_board), "cl_test": p1(k.caught_test200), "cl_imp": p1(k.caught_impossible), "cl_false": p1(k.false_alarm)}
px = rd("proxy")
px["hit"] = px.proxy.astype(bool)
y = px.groupby("field").agg(income=("income", "mean"), region=("region", "mean"), hit=("hit", "sum"))
lab = {"first_gen": "First in family at university", "extracurricular": "Extracurricular score", "private_school": "Private school", "english_score": "English score",
       "gap_year": "Gap year", "volunteer_hours": "Volunteer hours", "reference_score": "Reference score", "sports": "Sports", "essay_score": "Essay score"}
f2 = lambda t: ("−" if round(t, 2) < 0 else "") + f"{abs(t):.2f}"
T["proxy"] = [[lab[j], f2(y.loc[j, "income"]), f2(y.loc[j, "region"]), f"{int(y.loc[j, 'hit'])} of 20"] for j in lab]
N["px_ref"] = str(int(y.loc["reference_score", "hit"]))

# ---- real data
R = rd("real_models")
rg = R.groupby("model").mean(numeric_only=True)
rows = (("Symbolic rules", "Symbolic rules (tree)", "r"), ("Neural network", "Neural network", "n"), ("Genetic algorithm", "Genetic algorithm", "g"), ("Ensemble", "Ensemble", "e"),
        ("Admission grade only (no AI)", "Admission grade only, no AI", "f"), ("Random pick", "Random pick", "x"), ("Our hybrid", "**Our hybrid**", "h"))
T["real"] = [[lb, p1(rg.loc[n, "graduated"]), r2(rg.loc[n, "ratio_gender"]), r2(rg.loc[n, "ratio_over23"]), r2(rg.loc[n, "ratio_parents"])] for n, lb, _ in rows]
for n, _, kk in rows:
    N |= {f"re_{kk}": p1(rg.loc[n, "graduated"]), f"re_{kk}_m": r2(rg.loc[n, "ratio_gender"]), f"re_{kk}_o": r2(rg.loc[n, "ratio_over23"]), f"re_{kk}_p": r2(rg.loc[n, "ratio_parents"])}

# ---- what if ability is not equal
u = rd("sensitivity").groupby(["gap", "model"]).mean(numeric_only=True)
T["sens"] = [[f"{gp:.1f}" + (" (our assumption)" if gp == 0 else ""), p1(u.loc[(gp, "Ensemble"), "acc_true"]), p1(u.loc[(gp, "Merit formula (no AI)"), "acc_true"]),
              p1(u.loc[(gp, "Our hybrid"), "acc_true"]), r2(u.loc[(gp, "Our hybrid"), "min_ratio"])] for gp in (0.0, 0.2, 0.4, 0.6)]
for gp in (2, 4, 6):
    N |= {f"u{gp}_{k}": p1(u.loc[(gp / 10, n), "acc_true"]) for k, n in (("e", "Ensemble"), ("f", "Merit formula (no AI)"), ("h", "Our hybrid"), ("h0", "Hybrid, no context seats"), ("free", "Hybrid, marks may be dropped"))}
    N[f"u{gp}_ratio"] = r2(u.loc[(gp / 10, "Our hybrid"), "min_ratio"])

# ---- worked example
W = json.loads((RES / "worked_examples.json").read_text(encoding="utf8"))
e, pt = W["refused_near_cutoff"], W["points_per_unit"]
f1 = lambda t: ("−" if round(t, 2) < 0 else "+") + f"{abs(t):.2f}"
fl = {"matric_pct": "Matric %", "hssc_pct": "HSSC %", "entry_test": "Entry test"}
T["worked"] = [[fl.get(c, lab.get(c, c)), f"{e['values'][c]:.1f}", f"{e['typical'][c]:.1f}", f"{pt[c]:.3f}", f1(e["contributions"][c]), f"+{e['extra_marks_needed'][c]:.1f}"] for c in W["fields"]]
N |= {"we_score": f1(e["score"]), "we_typ": f1(e["typical_score"]), "we_cut": f1(e["cut_off"]), "we_rank": str(e["rank"]), "we_hssc": f"{e['extra_marks_needed']['hssc_pct']:.1f}",
      "we_open": str(round(350 * (1 - W["share"]))), "we_share": f"{W['share'] * 100:.0f}"}
for c, t in (("matric_pct", "m"), ("hssc_pct", "h"), ("entry_test", "t")):
    N |= {f"wn_{t}": f"{W['need_award']['values'][c]:.1f}", f"wf_{t}": f"{W['fails_rule']['values'][c]:.1f}", f"wc_{t}": f"{W['context_seat']['values'][c]:.1f}", f"pt_{t}": f"{pt[c]:.3f}",
          f"we_{t}": f"{e['values'][c]:.1f}"}
fl2 = {"matric_pct": "matric", "hssc_pct": "HSSC", "entry_test": "entry test"}
N["score_eq"] = " + ".join(f"{pt[c]:.3f} × {fl2.get(c, lab.get(c, c).lower())}" for c in W["fields"]) + f" − {abs(W['intercept']):.2f}"
assert W["intercept"] < 0
N |= {"wn_inc": f"{W['need_award']['values']['monthly_income_k']:.0f}", "pt_b": f"{abs(W['intercept']):.2f}", "wc_score": f1(W["context_seat"]["score"])}
assert all(W["checks"].values()), W["checks"]
# Sentences in the report that would become false if these results ever changed:
assert N["ab_norule_ch"] == "0.0", "section 6 says the rules changed no decision"
assert all(e["values"][c] > e["typical"][c] for c in W["fields"]) and int(N["we_open"]) < e["rank"] <= 350, "section 6 describes this applicant"
assert float(N["h_true"]) == max(float(r[2]) for r in T["models"]) and float(N["h_ratio"]) >= 0.8
assert all(float(r[3]) >= max(float(r[1]), float(r[2])) for r in T["sens"]), "section 13: hybrid stays the most correct"
assert max(float(N[f"{k}_ratio"]) for k in "nger") == float(N["r_ratio"]) and min(float(N[f"{k}_ratio"]) for k in "nger") == float(N["n_ratio"])
assert float(N["rv_flagged_disadv"]) < float(N["rv_flagged_others"]) + 2
Path(__file__).with_name("numbers.json").write_text(json.dumps({"N": N, "T": T}, indent=1, ensure_ascii=False), encoding="utf8")
print(len(N), "numbers,", len(T), "tables")
