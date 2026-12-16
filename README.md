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
