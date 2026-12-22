# CS-370 AI: Complex Engineering Problem (CEP)

**A Responsible Design for University Admission and Scholarship Recommendation**

Military College of Signals (NUST), class SE-30 (B).
Syed M Ali Jawwad (510557), Ameer Usman (509042), Muhammad Aashir Aslam (506616).

## What is here

| Folder | Contents |
|---|---|
| `experiment/` | Code for the study, its tests and all results |
| `diagrams/` | Architecture, one applicant's journey, forward chaining (PNG and SVG) |
| `report/` | The report, the text it is built from, and the slides |

## The design in short

1. Clean the record and flag anything missing or changed.
2. Rules (forward chaining) check the 60% minimums.
3. Fields that reveal income or region are blocked.
4. A genetic algorithm picks extra fields and the share of context seats (at most 15%). The three marks are always used.
5. A small logistic regression ranks the applicants.
6. People make every decision. Scholarships run as a separate service.

## Run it again

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python experiment\check_parts.py      # quick tests
.\.venv\Scripts\python experiment\run_experiment.py   # main study, about 3 minutes
.\.venv\Scripts\python experiment\sensitivity.py      # what if ability is not equal, about 1 minute
.\.venv\Scripts\python experiment\real_study.py       # real student records, about 1 minute
.\.venv\Scripts\python experiment\draw_charts.py
.\.venv\Scripts\python diagrams\draw_diagrams.py
```

Then build the report:

```powershell
.\.venv\Scripts\python report\collect_numbers.py              # collects every number from the results
node report\build_report.js
powershell -ExecutionPolicy Bypass -File report\finish.ps1   # contents page and PDF, needs Word
```

The text is in `report/content.js`. Names such as `{{h_true}}` are filled from the results, so the report cannot disagree with the experiment.

## Data

The main study uses generated applicants, so no real person is in it. The design was settled on datasets 1-19, 42 and 101-120;
the reported results come from datasets 201-220, which were generated afterwards. The second study uses UCI dataset 697 (CC BY 4.0), see `experiment/real_data/README.md`.
