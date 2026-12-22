"""Check a finished report (also after it was rewritten by hand):
every number is a known result or a known fact, references are used in order, and no old wrong claim is back.

Run:  .venv\\Scripts\\python report\\check_report.py [file.docx]
"""
import json
import re
import sys
import zipfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf8")
HERE = Path(__file__).parent
f = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "CS370_CEP_Report_v2.docx"
xml = zipfile.ZipFile(f).read("word/document.xml").decode("utf8")
paras = [re.sub(r"<w:tab/>", " ", p) for p in re.findall(r"<w:p[ >].*?</w:p>", xml, flags=re.S)]
paras = ["".join(re.findall(r"<w:t(?: [^>]*)?>([^<]*)</w:t>", p)) for p in paras if "PAGEREF" not in p]
paras = [p.replace("&gt;", ">").replace("&lt;", "<").replace("&amp;", "&").replace("&quot;", '"') for p in paras]
start = next(i for i, p in enumerate(paras) if p.strip().endswith("References") and len(p) < 20)
end = next(i for i, p in enumerate(paras) if p.startswith("Appendix A") and i > start)
body, refs = paras[:start] + paras[end:], [p for p in paras[start + 1:end] if p.startswith("[")]

data = json.loads((HERE / "numbers.json").read_text(encoding="utf8"))
known = set()
for v in [*data["N"].values(), *(c for t in data["T"].values() for r in t for c in r)]:
    known |= set(re.findall(r"\d+(?:\.\d+)?", str(v)))
# Facts and settings that are not results. Each one was checked against the code or its source.
known |= set("""510557 509042 506616 30 370 22 24 2020 2026 2027 1991 0.4 0.80 0.85 0.5 0.10 0.003 20 5,000 4,000 1,000 350 18 35 8 5 10 15 12 60 60,000 80 75 40 50 3 2 1 4 6 7 9 11 13 14
16 32 300 1.00 1,000, 23 4,424 3,630 0 60.4 74.2 70.5 3.5 74.1 74.3 90""".split())
bad = []
for p in body:
    q = re.sub(r"\[\d+\]|(Table|Figure|Sections?|Article) \d+(\.\d+)*|\bR\d+\b|^\d+(\.\d+)?\.? ", " ", p)
    bad += [(n, p[:90]) for n in re.findall(r"\d[\d,]*(?:\.\d+)?", q) if n.rstrip(",") not in known]
print("numbers not found in the results:", len(bad), *bad, sep="\n  ")

used = [int(n) for p in body for n in re.findall(r"\[(\d+)\]", p)]
first = list(dict.fromkeys(used))
print("references in order of use:", first == sorted(first) and first == list(range(1, len(refs) + 1)), f"({len(first)} used, {len(refs)} listed)")
for kind in ("Table", "Figure"):
    caps = [int(m[1]) for p in body if (m := re.match(kind + r" (\d+)\. ", p))]
    told = {int(n) for p in body if not re.match(kind + r" \d+\. ", p) for n in re.findall(kind + r" (\d+)", p)}
    print(f"{kind}s numbered in order: {caps == list(range(1, len(caps) + 1))}; not mentioned in the text: {sorted(set(caps) - told)}")
OLD = ["special-category", "special category data", "no public admission dataset includes", "ensemble makes the recommendation", "threshold gene", "HSSC ≥ 50", "≥ 33", "{{", "undefined", "NaN", "SENS"]
print("old or broken text:", [o for o in OLD if any(o in p for p in body)])
print("words in body:", sum(len(p.split()) for p in body))
