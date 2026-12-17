// Content of the CEP report. Built by report/build_report.js.
// Markup inside strings: **bold**, *italic*. Numbers come from experiment/results/summary.md.
module.exports = {
  kicker: "CS-370 Artificial Intelligence  ·  Complex Engineering Problem",
  title: "A Responsible AI Design for University Admission and Scholarship Recommendation",
  authors: [["Syed Muhammad Ali Jawwad", "510557"], ["Muhammad Aashir Aslam", "506616"], ["Ameer Usman", "509042"]],
  affiliation: "BESE-30AB, Military College of Signals, National University of Sciences and Technology (NUST)  ·  December 2026",
  stamp: "CS-370 CEP  ·  BESE-30AB  ·  Jawwad (510557), Aslam (506616), Usman (509042)",
  abstract:
    "A university wants AI support for screening thousands of admission and scholarship applications. The data is incomplete, " +
    "unbalanced and shaped by past decisions that favoured wealthier, urban applicants. We analyse four AI approaches for this task: " +
    "symbolic rule learning, neural networks, genetic algorithms and ensembles. We compare them on accuracy, explainability, data and " +
    "compute needs, robustness, and fitness for high-stakes use. A small study on 5,000 synthetic applicants supports the comparison. " +
    "Every approach, when tuned for accuracy alone, copied the historical bias: admit rates differed by up to 22 percentage points between groups. " +
    "We propose a hybrid: a public rules gate, a genetic algorithm that chooses input fields under a fairness penalty, and a reweighed " +
    "ensemble whose recommendations always go to human reviewers. The hybrid cut the largest group gap from 21.8 to 8.9 points and raised the lowest group admit-rate ratio from 0.45 to 0.72, still short of the four-fifths (0.80) line. " +
    "It agreed 2.2 points less with past decisions, but was 3.8 points more accurate at identifying truly qualified applicants. " +
    "We set out the safeguards, the architecture and an ethical risk assessment, and defend each trade-off.",
  keywords: "admission decisions, algorithmic fairness, explainable AI, genetic algorithms, ensemble learning, human oversight",

  body: [
    // ------------------------------------------------------------------ 1
    { h1: "Introduction" },
    { p: "Admission and scholarship decisions shape students' lives. An AI system that ranks applicants can speed up review and " +
      "make it more consistent, but it can also hide unfairness behind a number. In 2020, the algorithm used to award UK A-level grades " +
      "downgraded students from historically weaker schools and was withdrawn after public protest [1]. The EU AI Act now classes AI " +
      "used for admission to education as **high-risk**. Such systems need risk management, data governance, human oversight and " +
      "transparency [2]." },
    { p: "This report treats the brief as an engineering design problem with both technical and social constraints. We make four contributions:" },
    { bullets: [
      "**An analysis and comparison** of four AI approaches against the five criteria in the brief (Sections 3–4), backed by a controlled experiment.",
      "**A justified hybrid design** that combines the strengths of three approaches (Section 5).",
      "**Concrete safeguards** for each of the seven responsible-AI principles, and a ranked list of ethical issues (Section 6).",
      "**A system architecture** (Section 7), **an ethical risk assessment** (Section 8) and **a defence of the accuracy–fairness trade-off** (Section 9).",
    ] },

    // ------------------------------------------------------------------ 2
    { h1: "Problem and Data" },
    { p: "Each application contains academic records (matric and HSSC percentages), an entry-test score, extracurricular activities, " +
      "an essay, references, and socioeconomic details for need-based aid. The system makes two recommendations. The first is whether " +
      "to admit, with a fixed number of seats (about 35% of applicants). The second is whether to award a scholarship, which goes to " +
      "only about 8% of applicants. The admissions committee makes the final decision." },
    { p: "Five properties of the data make the problem hard." },
    { bullets: [
      "**Historical bias.** Past decisions, the only labels available, carry earlier committees' preferences.",
      "**Proxies.** Fields such as private schooling or English score stand in for income even when income itself is removed.",
      "**Missing and inconsistent records.** These are more common for disadvantaged applicants, so how gaps are handled is itself a fairness question.",
      "**Class imbalance.** Scholarships are rare.",
      "**Unequal group sizes.** Rural and low-income applicants are minorities in the data.",
    ] },
    { p: "Sensitive data also falls under data-protection law: Pakistan's draft Personal Data Protection Bill [3] and, for international " +
      "applicants and as a benchmark, the GDPR [4]. The GDPR also restricts decisions based *solely* on automated processing (Art. 22)." },
    { p: "**Experimental setting.** No public admission dataset includes the sensitive attributes needed to measure fairness. " +
      "We therefore generated 5,000 *synthetic* applicants with 18 fields, using these assumptions:" },
    { bullets: [
      "True ability is distributed identically in every group.",
      "Measured scores are lower for low-income and rural applicants, who have the same ability but fewer resources.",
      "Historical decisions add a direct penalty for low income, rural origin and gender.",
      "About 5–12% of values are missing.",
    ] },
    { p: "Because the data is synthetic, we also know who is *truly qualified*: the top 35% by ability. That lets us measure two kinds of " +
      "accuracy. **Agreement with past decisions** is the usual metric, but it rewards copying bias. **Accuracy against true " +
      "qualification** measures getting the right answer. Fairness is measured as the **admit-rate gap**: the difference in admit " +
      "rates between advantaged and disadvantaged groups, in percentage points (pp). The data was split 60/20/20 into training, " +
      "validation and test sets; all figures below are on the 1,000 test applicants. These results illustrate the trade-offs and are " +
      "not evidence about any real university." },

    // ------------------------------------------------------------------ 3
    { h1: "Analysis of the Four AI Approaches" },
    { h2: "Symbolic learning (rule-based)" },
    { p: "Symbolic learning represents knowledge as readable IF–THEN rules. These can be written by experts (for example, *IF HSSC ≥ 50% " +
      "AND entry test ≥ 33 THEN eligible*) or learned from data by decision-tree induction [5]. We learned a depth-4 tree, which gives " +
      "15 rules. A typical learned rule is: *IF HSSC > 74.5 AND matric ≤ 78.5 AND extracurricular > 3.5 THEN admit.*" },
    { bullets: [
      "**Strength:** it is fully transparent: a committee member, an auditor or an applicant can follow every decision path.",
      "**Strength:** it trains in milliseconds, needs little data, and expresses fixed eligibility policy exactly.",
    
      "**Limitation:** its hard thresholds are brittle. It had the lowest agreement with past decisions (85.5%).",
      "**Limitation:** it degraded most when data was missing or noisy: −8.4 pp at 40% extra missing values.",
      "**Limitation:** it cannot weigh many weak signals together.",
    ] },
    { p: "Readability cuts both ways. Two of the learned rules split on *income band* and *monthly income*, so the tree had copied " +
      "the historical bias. But this was visible at a glance, which is exactly why interpretable models are recommended for " +
      "high-stakes use [6]." },

    { h2: "Neural networks" },
    { p: "A multilayer perceptron learns non-linear combinations of the inputs through layers of weighted units trained by " +
      "backpropagation [7]. Our network had two hidden layers (32 and 16 units, 1,345 weights) and used early stopping." },
    { bullets: [
      "**Strength:** it captures interactions between fields that rules miss, reaching 89.2% agreement. It was also the most stable " +
      "under heavy noise (−6.0 pp at 1 standard deviation of added noise).",
      "**Black box:** a single prediction cannot be traced to reasons without approximate after-the-fact tools such as SHAP [8].",
      "**Data hunger:** it needs large, clean datasets and careful tuning.",
      "**Rare classes:** scikit-learn's network has no class weighting, so it handled the rare scholarship class worst (F1 0.60).",
      "**Bias:** it reproduced the bias almost fully, with a 21.3 pp income gap.",
      "**Accuracy:** it gave no accuracy advantage over the ensemble on this tabular data.",
    ] },

    { h2: "Genetic algorithms" },
    { p: "A genetic algorithm (GA) is an optimiser, not a predictor. It evolves a population of candidate solutions through selection, " +
      "crossover and mutation [15]. We use it to search for the subset of input fields and the decision cut-off for a logistic-regression model:" },
    { bullets: [
      "**Chromosome:** one bit per field plus a real-valued threshold.",
      "**Fitness:** validation accuracy minus λ × the largest admit-rate gap. Any solution that admits outside the 30–40% seat range scores −1.",
      "**Operators:** tournament selection (size 3), uniform crossover, bit-flip mutation (rate 1/n) and elitism (2).",
      "**Search size:** 50 chromosomes over 40 generations.",
    ] },
    { bullets: [
      "**Strength:** a GA can optimise objectives that gradient methods cannot. Our fitness, which combines a fairness gap and a seat limit, has no gradient.",
      "**Strength:** its output is readable: a list of fields and one threshold.",
    
      "**Limitation:** it is the slowest approach (about 10 s here, against under 1 s for the others).",
      "**Limitation:** it is stochastic, so the seed must be fixed and recorded.",
      "**Limitation:** it optimises whatever it is told. With accuracy as the only goal (λ = 0), it *selected gender and income band* as inputs and " +
      "reached 90.0% agreement with a 20.6 pp gap. With a fairness penalty, it dropped proxies such as private schooling and English " +
      "score, keeping only matric, HSSC, entry test and references.",
    ] },

    { h2: "Ensemble methods" },
    { p: "Ensembles combine diverse models so that their errors partly cancel out [9]. We averaged the probabilities of three models: " +
      "gradient-boosted trees [10], a random forest of 300 trees [11] and a logistic regression." },
    { bullets: [
      "**Strength:** it had the highest accuracy (90.2% agreement).",
      "**Strength:** it is robust: −5.6 pp with 40% extra missing values.",
      "**Strength:** with class weighting it was the best on scholarships (F1 0.72).",
      "**Strength:** tree models also handle missing values and mixed field types well.",
    
      "**Limitation:** it is hard to explain: about 500 trees cannot be read directly. It needs global explanations (which fields matter most) and " +
      "local ones (why this applicant got this score).",
      "**Limitation:** its accuracy makes it the most faithful copier of past bias. It had the largest income gap among qualified applicants: 38.6 pp.",
    ] },

    // ------------------------------------------------------------------ 4
    { h1: "Comparative Analysis" },
    { p: "Table 1 compares the four approaches on the brief's five criteria, drawing on the literature and our experiment. " +
      "Table 2 gives the measured results, with our hybrid (Section 5) added for reference." },
    { table: {
      caption: "Comparison of the four approaches on the five criteria in the brief",
      cols: [1.25, 2, 2, 2, 2],
      head: ["Criterion", "Symbolic rules", "Neural network", "Genetic algorithm", "Ensemble"],
      boldFirst: true, size: 16,
      rows: [
        ["Accuracy and reliability", "**Medium.** 85.5%; brittle at thresholds", "**High.** 89.2%; sensitive to tuning",
          "**High** (as an optimiser of the model). 90.0%", "**Highest.** 90.2%; very stable"],
        ["Interpretability and explainability", "**Very high.** Every path readable; bias visible", "**Low.** Black box; needs approximate post-hoc tools",
          "**High.** Output is a field list + one threshold", "**Medium.** Needs global + per-applicant explanation tools"],
        ["Data and compute needs", "**Low / very low.** Small data; milliseconds", "**High / medium.** Large clean data; tuning",
          "**Medium / high.** Many model fits per run (~10 s)", "**Medium / medium.** About 1 s; scales well"],
        ["Missing, noisy and imbalanced data", "**Weak.** −8.4 pp at +40% missing; F1 0.63", "**Medium.** Best under noise; no class weights (F1 0.60)",
          "**Medium.** −4.7 pp missing, −9.6 pp noise; F1 0.70", "**Strong.** −5.6 pp missing; F1 0.72 with weights"],
        ["Suitability for high-stakes use", "**Good for fixed eligibility policy**; too crude to rank alone", "**Poor** as the decision-maker: hard to explain or contest",
          "**Good** as a design-time optimiser that can encode fairness", "**Good** if wrapped in explanation, fairness controls and human review"],
      ],
      note: "Accuracy = agreement with past decisions on the test set. pp = percentage points. F1 = scholarship prediction (8% positive class).",
    } },
    { table: {
      caption: "Measured results on 1,000 synthetic test applicants",
      cols: [2.0, 1.15, 1.15, 1.0, 1.0, 1.25, 1.05, 1.25],
      align: ["l", "c", "c", "c", "c", "c", "c", "c"],
      head: ["Model", "Agreement with past", "Accuracy vs truth", "Income gap", "Rural gap", "Qualified-income gap", "Four-fifths ratio", "Size"],
      highlight: [4], size: 16,
      rows: [
        ["Symbolic rules (tree, depth 4)", "85.5%", "85.5%", "17.0", "14.1", "28.5", "0.52", "15 rules"],
        ["Neural network (32–16)", "89.2%", "85.4%", "21.3", "21.6", "33.5", "0.45", "1,345 weights"],
        ["Genetic algorithm (λ = 0)", "90.0%", "85.8%", "20.6", "15.7", "31.3", "0.50", "16 weights"],
        ["Ensemble (all fields)", "90.2%", "86.4%", "21.8", "20.3", "38.6", "0.45", "~500 trees"],
        ["**Our hybrid (Section 5)**", "**88.0%**", "**90.2%**", "**6.6**", "**8.9**", "**14.1**", "**0.72**", "4 fields + gate"],
      ],
      note: "Gaps are in percentage points (advantaged minus disadvantaged group). Qualified-income gap = difference in admit rates among truly qualified applicants only (equal opportunity [16]). Four-fifths ratio = lowest group admit rate ÷ highest, worst of income, region and gender; below 0.80 signals adverse impact [17].",
    } },
    { fig: { file: "experiment/results/figures/fig_tradeoff.png", width: 500,
      caption: "Trade-off between fairness and accuracy. Left: agreement with past (biased) decisions. Right: accuracy against true qualification. " +
        "Moving from the most accurate ensemble to our hybrid costs 2.2 pp of agreement with the past and gains 3.8 pp of real accuracy." } },
    { p: "**What the comparison shows.** No single approach wins on every criterion:" },
    { bullets: [
      "The two most accurate approaches (ensemble and neural network) are the least transparent, and they copy the most bias.",
      "Rules are transparent but too crude and too fragile to rank thousands of applicants on their own.",
      "The GA is not a rival predictor. It is a tool for *choosing* a model under constraints that matter here: fairness and the seat limit.",
    ] },
    { p: "Above all, Table 2 shows that **accuracy measured against past decisions is the wrong target**. It rewards whichever model " +
      "reproduces history most faithfully." },

    // ------------------------------------------------------------------ 5
    { h1: "Justification of the Selected Approach" },
    { p: "From the stakes of the problem we derived five requirements:" },
    { bullets: [
      "**R1.** Every recommendation can be explained to the applicant and the reviewer.",
      "**R2.** Fixed eligibility policy is applied exactly and publicly.",
      "**R3.** Accuracy is competitive and holds up when data is missing.",
      "**R4.** Group fairness can be measured and controlled.",
      "**R5.** A human makes and owns every final decision.",
    ] },
    { p: "We therefore select a **hybrid of symbolic rules, a genetic algorithm and an ensemble** (Fig. 2). It works in three stages:" },
    { bullets: [
      "**Rules gate (R2).** Hand-written, published minimums (HSSC ≥ 50%, entry test ≥ 33) apply the university's policy exactly. A " +
      "missing value never fails the gate; the case goes to a human instead.",
      "**GA field selection (R4, R1).** The GA searches only non-sensitive fields, with fitness = accuracy − λ × gap (λ = 1) under the " +
      "seat limit. It chose four fields: matric, HSSC, entry test and reference score. That makes the model smaller and easier to explain.",
      "**Reweighed ensemble (R3).** The ensemble is trained with Kamiran–Calders reweighing [12], so that each combination of income, " +
      "region and outcome carries balanced weight. A fairness-aware threshold then turns scores into *Admit*, *Review* or " +
      "*Not recommended*, each with its top reasons and a counterfactual (\"2 more entry-test points would change this\") [13].",
    ] },
    { p: "The ensemble is the strongest ranker, and the rules and the GA make up for its weaknesses. Explanation tools [8], [13] and " +
      "human review (R1, R5) cover the rest." },
    { p: "**Why not a neural network?** On tabular data of this size it was no more accurate than the ensemble, was the least " +
      "explainable, and needs more data. For a decision that applicants must be able to challenge, an opaque model needs a clear " +
      "accuracy benefit, and it had none [6]. We would reconsider only for unstructured inputs such as essay text, and only with " +
      "separate bias testing." },
    { p: "**Why not rules alone?** They had the lowest accuracy, and they degraded fastest with missing data. We keep them where " +
      "rigidity is a virtue: public eligibility policy." },
    { p: "**Cost.** The hybrid scores 2.2 pp lower than the ensemble on agreement with past decisions. Section 9 explains why that is the right price." },

    // ------------------------------------------------------------------ 6
    { h1: "Ethical and Social Analysis" },
    { p: "We ranked the ethical issues by how severe and how likely the harm is:" },
    { bullets: [
      "**(1) Discrimination through historical bias and proxies.** This is the highest priority. It harms life chances, falls on " +
      "already-disadvantaged groups, and was present in every baseline.",
      "**(2) Automation bias.** The risk that reviewers rubber-stamp the score, so that no human is really accountable.",
      "**(3) Privacy of financial and sensitive data.**",
      "**(4) Opacity towards applicants.**",
      "**(5) Exclusion of applicants with missing or non-standard records**, such as other exam boards or gap years.",
      "**(6) Model drift and applicants gaming the system** over time.",
    ] },
    { p: "Table 3 maps each principle in the brief to concrete safeguards." },
    { table: {
      caption: "Responsible-AI principles with technical and organisational safeguards",
      cols: [1.25, 3.2, 3.0], boldFirst: true, size: 16, split: true,
      rows: [
        ["Fairness", "Sensitive fields removed from model inputs. GA drops proxy fields. Reweighing. Fairness-aware threshold. Gap dashboard for income, region, gender and disability. Any group ratio below 0.80 (four-fifths rule [17]) raises an alert and blocks automatic release of a model update.",
          "Ethics board sets and reviews fairness targets. Yearly independent audit with a published summary."],
        ["Privacy", "Collect only needed fields. Encryption at rest and in transit. Sensitive fields kept in a separate vault, readable only by the fairness monitor. Role-based access with an access log. Pseudonymised training data.",
          "Data-protection impact assessment before launch [3], [4]. Retention limit, then deletion. A named data-protection officer."],
        ["Transparency", "Notice on the application form explaining what the AI does and does not decide. Model card listing data, fields, metrics and known limits [14].",
          "Public admissions-policy page. Applicants can ask what data was used about them."],
        ["Explainability", "Top reasons for every score. Counterfactual (\"what would change it\"). Global field-importance report. Readable gate rules.",
          "Reviewers trained to read the reasons. Each decision letter states the main reasons."],
        ["Accountability", "Audit log of each recommendation, model version, reviewer and any override with its reason.",
          "A named committee member signs each decision. The admissions director owns the system; the ethics board approves model changes."],
        ["Human oversight", "Full review for every case with missing key data or a score within 0.05 of the cut-off (16.4% of test applicants), plus a 10% random sample of the rest.",
          "The committee can override any recommendation. The override rate is monitored to detect rubber-stamping. Appeals go to a different reviewer."],
        ["Inclusiveness", "Missing values are filled in and flagged, never treated as a fail. Grades from different exam boards are converted to one scale. Need-based scholarship ranking.",
          "Forms in Urdu and English. Assisted application centres and fee waivers. Accessible formats and adjustments for applicants with disabilities."],
      ],
      head: ["Principle", "Technical safeguards", "Organisational safeguards"],
    } },

    // ------------------------------------------------------------------ 7
    { h1: "Proposed System Architecture" },
    { fig: { file: "diagrams/architecture.png", width: 600,
      caption: "Conceptual architecture. Numbered badges match Part C items 1–6. The dashed line shows that sensitive fields reach only the fairness monitor, never the model." } },
    { p: "Fig. 2 shows how the selected approach and the safeguards fit together:" },
    { bullets: [
      "**(1) Data collection and preprocessing.** Applicant data is validated, de-duplicated and converted to common scales. Gaps are " +
      "filled with a \"was missing\" flag, and training data is reweighed.",
      "**(2) AI decision support.** The rules gate, the GA-selected fields and the ensemble produce a recommendation with a confidence " +
      "score. Scholarships are ranked separately on merit and financial need.",
      "**(3) Fairness and bias monitoring.** Every score is logged. Using sensitive fields from the vault, the monitor tracks group " +
      "gaps and the four-fifths ratio. It raises an alert when any group falls below 0.80 and blocks a model update that fails the check until the ethics board reviews it.",
      "**(4) Explainability and transparency.** This module attaches reasons and counterfactuals for both the reviewer and the decision letter.",
      "**(5) Privacy.** Privacy controls cover the whole pipeline.",
      "**(6) Human review and final decision.** The committee reviews all flagged cases plus a random sample, may override with a logged " +
      "reason, and signs the final decision. Appeals are re-checked by a different reviewer, and their outcomes feed back into monitoring.",
    ] },
    { p: "In short, the AI *recommends*, the safeguards check it, and people *decide*. This keeps the system out of the " +
      "\"solely automated\" category of GDPR Art. 22 [4]." },

    // ------------------------------------------------------------------ 8
    { h1: "Ethical Risk Assessment" },
    { table: {
      caption: "Ethical risk assessment (L = likelihood, I = impact; H = high, M = medium, L = low)",
      cols: [2.3, 0.45, 0.45, 3.6, 1.35],
      align: ["l", "c", "c", "l", "l"], size: 16,
      head: ["Risk", "L", "I", "Mitigation", "Owner"],
      rows: [
        ["Model copies historical bias against low-income or rural applicants", "H", "H", "Sensitive fields excluded; GA fairness penalty; reweighing; four-fifths (0.80) alert blocks release", "Ethics board"],
        ["Proxy fields reintroduce bias (school type, English score)", "H", "M", "GA proxy screening; field-level gap checks before each release", "Data science team"],
        ["Reviewers rubber-stamp scores (automation bias)", "M", "H", "Reasons shown, not just scores; random-sample reviews; override-rate monitoring; training", "Admissions director"],
        ["Leak or misuse of financial or sensitive data", "M", "H", "Encryption; separate vault; least-privilege access; access logs; retention limit", "Data-protection officer"],
        ["Applicants with missing or non-standard records are disadvantaged", "M", "M", "Missing values never fail the gate; flagged for human review; grade conversion", "Admissions committee"],
        ["Hard eligibility cut-offs widen gaps (seen in our study: 11 → 14 pp)", "M", "M", "Near-threshold cases sent to humans; cut-offs reviewed yearly against fairness data", "Academic council"],
        ["Unexplained rejections; no way to contest them", "M", "H", "Reasons and counterfactual in every letter; appeal within 14 days to a different reviewer", "Admissions committee"],
        ["Drift or gaming changes model behaviour over time", "M", "M", "Re-test after every update; yearly retraining with approval; monitoring of input distributions", "Data science team"],
      ],
    } },

    // ------------------------------------------------------------------ 9
    { h1: "Defending Ethical Choices Against Accuracy" },
    { fig: { file: "experiment/results/figures/fig_fairness_ladder.png", width: 420,
      caption: "Adding safeguards one at a time to the most accurate ensemble. The largest admit-rate gap falls from 21.8 to 8.9 pp, while agreement with past decisions falls only from 90.2% to 88.0%." } },
    { p: "Our design gives up some measured accuracy. We defend this on four grounds, then state one open problem." },
    { p: "**1. The lost \"accuracy\" is mostly accuracy at repeating bias.** Agreement with past decisions fell 2.2 pp (about 22 of " +
      "1,000 applicants). Accuracy against true qualification *rose* from 86.4% to 90.2%. The qualified-applicant income gap fell from " +
      "38.6 to 14.1 pp. The decisions that changed mostly went to qualified low-income and rural applicants whom the biased model rejected." },
    { p: "**2. Some choices are not up for trade.** Using gender, income or region to rank applicants is direct discrimination. These " +
      "are special-category data under data-protection law [4]. The EU AI Act also requires high-risk systems to examine and reduce " +
      "bias [2]. A more accurate model that breaks these rules is not acceptable." },
    { p: "**3. We stopped before fairness became harmful.** In our sweep, every λ from 0.25 up cut the largest gap from " +
      "14.1 pp (λ = 0) to 7.7–10.9 pp, but not steadily (λ = 0.5 was worse than 0.25), so differences beyond that are mostly " +
      "single-run noise. We keep λ = 1, whose four fields are the simplest to explain. Forcing a zero gap would require group-specific thresholds, which is a different kind of unequal treatment. The " +
      "remaining gap partly reflects real differences in measured preparation. Those are better addressed with human review, need-based " +
      "scholarships and outreach than by bending the model. The ethics board records λ and the 0.80 limit and reviews them every year." },
    { p: "**4. We report our own trade-offs.** The hard eligibility gate *raised* the qualified-income gap from 11.0 to 14.1 pp. " +
      "We keep the gate because the minimums are public university policy. In response, near-threshold cases go to humans, and the " +
      "risk register asks for the cut-offs to be reviewed. Our hybrid is also slightly less robust to missing data than the full " +
      "ensemble (−7.1 vs −5.6 pp), because it uses fewer fields. This is why missing key data always triggers human review." },
    { p: "**5. Our hybrid does not yet pass our own monitor.** Its lowest ratio is 0.72 for rural applicants (income 0.79, gender 0.88), " +
      "up from 0.45 but below 0.80; no λ in our sweep passes (best 0.76). So our own alert fires and the model cannot go live without " +
      "ethics-board review. A pilot would send every rural and low-income case near the cut-off to a human." },

    // ------------------------------------------------------------------ 10
    { h1: "Limitations and Conclusion" },
    { p: "**Limitations of the study:**" },
    { bullets: [
      "The data is synthetic and assumes equal ability across groups.",
      "Real systems never observe \"true qualification\". They would use outcomes such as first-year GPA, which carry their own biases.",
      "Results come from a single random seed and a modest sample, and the small gender gap was within noise.",
    ] },
    { p: "**Conclusion.** Each of the four approaches brings something, but none is enough alone. Accuracy-only models in all four " +
      "approaches learned the historical bias. The selected hybrid has three parts:" },
    { bullets: [
      "transparent rules for fixed policy;",
      "a fairness-constrained genetic algorithm for choosing fields and thresholds;",
      "a reweighed, explained ensemble for ranking.",
    ] },
    { p: "It sits inside a privacy-protecting, monitored and human-led process. It stays within 2.2 pp of the ensemble's accuracy, greatly reduces " +
      "group gaps (though not yet to the four-fifths line), and leaves every consequential decision with an accountable person." },

    // ------------------------------------------------------------------ refs
    { h1: "References", unnumbered: true },
    { refs: [
      "Ofqual, *Awarding GCSE, AS, A level, Advanced Extension Awards and Extended Project Qualifications in Summer 2020: Interim Report*. Coventry, UK, Aug. 2020.",
      "European Parliament and Council, \"Regulation (EU) 2024/1689 laying down harmonised rules on artificial intelligence (Artificial Intelligence Act),\" *Official Journal of the EU*, Jul. 2024, Art. 10, 13, 14 and Annex III(3).",
      "Ministry of Information Technology and Telecommunication, Government of Pakistan, *Personal Data Protection Bill* (draft), Islamabad, 2023.",
      "European Parliament and Council, \"Regulation (EU) 2016/679 (General Data Protection Regulation),\" *Official Journal of the EU*, 2016, Art. 5, 9, 22 and 35.",
      "J. R. Quinlan, \"Induction of decision trees,\" *Machine Learning*, vol. 1, no. 1, pp. 81–106, 1986.",
      "C. Rudin, \"Stop explaining black box machine learning models for high stakes decisions and use interpretable models instead,\" *Nature Machine Intelligence*, vol. 1, no. 5, pp. 206–215, 2019.",
      "I. Goodfellow, Y. Bengio and A. Courville, *Deep Learning*. Cambridge, MA, USA: MIT Press, 2016.",
      "S. M. Lundberg and S.-I. Lee, \"A unified approach to interpreting model predictions,\" in *Advances in Neural Information Processing Systems 30*, 2017, pp. 4765–4774.",
      "T. G. Dietterich, \"Ensemble methods in machine learning,\" in *Multiple Classifier Systems*, LNCS 1857. Berlin: Springer, 2000, pp. 1–15.",
      "J. H. Friedman, \"Greedy function approximation: A gradient boosting machine,\" *Annals of Statistics*, vol. 29, no. 5, pp. 1189–1232, 2001.",
      "L. Breiman, \"Random forests,\" *Machine Learning*, vol. 45, no. 1, pp. 5–32, 2001.",
      "F. Kamiran and T. Calders, \"Data preprocessing techniques for classification without discrimination,\" *Knowledge and Information Systems*, vol. 33, no. 1, pp. 1–33, 2012.",
      "S. Wachter, B. Mittelstadt and C. Russell, \"Counterfactual explanations without opening the black box: Automated decisions and the GDPR,\" *Harvard Journal of Law & Technology*, vol. 31, no. 2, pp. 841–887, 2018.",
      "M. Mitchell *et al.*, \"Model cards for model reporting,\" in *Proc. Conf. on Fairness, Accountability, and Transparency*, 2019, pp. 220–229.",
      "J. H. Holland, *Adaptation in Natural and Artificial Systems*. Ann Arbor, MI, USA: University of Michigan Press, 1975.",
      "M. Hardt, E. Price and N. Srebro, \"Equality of opportunity in supervised learning,\" in *Advances in Neural Information Processing Systems 29*, 2016, pp. 3315–3323.",
      "U.S. Equal Employment Opportunity Commission *et al.*, \"Uniform guidelines on employee selection procedures,\" 29 C.F.R. § 1607.4(D), 1978.",
    ] },
  ],
};
