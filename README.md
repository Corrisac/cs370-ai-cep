# CS-370 AI — Complex Engineering Problem (CEP)

**AI-Based University Admission and Scholarship Recommendation System**

Military College of Signals, BESE-30AB.

## Team
- Syed Muhammad Ali Jawwad (510557)
- Muhammad Aashir Aslam (506616)
- Ameer Usman (509042)

## Deliverables
- Project report (6–8 pages, Word)
- Comparative analysis table of four AI approaches
- System architecture diagram
- Ethical risk assessment
- Presentation (10–15 minutes)

## Phase 1: experiment (synthetic data)

A small supporting study on 5,000 **made-up** applicants (no real people). It compares four approaches:
- symbolic rules (decision tree);
- a neural network;
- a genetic algorithm;
- an ensemble.

It then shows what each fairness safeguard costs in accuracy and gains in fairness.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python experiment\run_experiment.py
```

It takes about 2 minutes. The results go to `experiment/results/`: start with `summary.md`. The charts are in `experiment/results/figures/`.

## Phase 3: diagrams

```powershell
.\.venv\Scripts\python diagrams\draw_diagrams.py
```

This writes two diagrams to `diagrams/`, each as a 300-dpi PNG and an SVG:
- `architecture`: the system architecture, with Part C items 1–6 numbered;
- `applicant_journey`: one applicant's path through the system, from application to appeal, showing where humans decide.

## Phase 2: report

```powershell
cd report; npm install; cd ..
node report\build_report.js
```

The report text lives in `report/content.js`, and `report/build_report.js` turns it into `report/CS370_CEP_Report.docx`, an 8-page single-column Word document. A PDF copy is next to it.

## Phase 4: presentation

```powershell
node report\build_deck.js
```

This writes `report/CS370_CEP_Slides.pptx`: 17 main slides and 3 backup slides, with speaker notes on every slide that say who presents it. Every slide uses PowerPoint's Morph transition. Objects named with a `!!` prefix are matched across slides: the four approach cards, the "largest gap" meter, and the architecture zoom. Morph needs PowerPoint 2019 or Microsoft 365; older versions fall back to a fade.
