// Builds the CEP presentation: report/CS370_CEP_Slides.pptx
// Run from the repository root:  node report/build_deck.js
//
// Every slide uses PowerPoint's Morph transition. Objects whose names start with "!!" are matched
// across consecutive slides, so they glide, grow or shrink instead of cutting:
//   - three pastel background circles drift on every slide;
//   - a progress line along the top grows through the talk;
//   - the four approach cards become the comparison column heads, then small result chips,
//     then three of them merge into the hybrid pipeline while the neural-network card drops out;
//   - a "largest gap" meter appears when bias is found (21.8 pp) and shrinks to 8.9 pp on the ladder;
//   - the architecture diagram zooms into the privacy band, then into human review.
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");
const JSZip = require(require.resolve("jszip", { paths: [require.resolve("pptxgenjs")] }));

const ROOT = path.resolve(__dirname, "..");
const R = (p) => path.join(ROOT, p);
const OUT = R("report/CS370_CEP_Slides.pptx");
const STAMP = "CS-370 CEP  ·  Jawwad (510557)  ·  Aslam (506616)  ·  Usman (509042)";

// same colour code as the diagrams: blue = models, green = safeguards, orange = people, grey = data
const K = {
  bg: "FFFFFF", ink: "191919", ink2: "5B6470", ink3: "8C959F", line: "DDE2E8", panel: "F6F8FB",
  blue: "257DE0", blueD: "174F94", blueL: "EAF2FD",
  green: "00A383", greenD: "00684F", greenL: "E7F6F1",
  orange: "F47230", orangeD: "A4430F", orangeL: "FDF0E8",
  yellow: "F2A600", grey: "8C959F", greyL: "F3F4F6",
};
const HEAD = "Segoe UI Semibold", BODY = "Segoe UI";
const W = 13.333, H = 7.5, M = 0.6;

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.title = "A Responsible AI Design for University Admission and Scholarship Recommendation";
pres.author = "Syed Muhammad Ali Jawwad, Muhammad Aashir Aslam, Ameer Usman";
pres.subject = "CS-370 Artificial Intelligence, Complex Engineering Problem";
pres.theme = { headFontFace: HEAD, bodyFontFace: BODY };

pres.defineSlideMaster({
  title: "Base", background: { color: K.bg },
  objects: [{ text: { text: STAMP, options: { x: M, y: 7.05, w: 8, h: 0.3, fontFace: BODY, fontSize: 10, color: K.ink3, margin: 0, valign: "middle" } } }],
  slideNumber: { x: 12.25, y: 7.05, w: 0.5, h: 0.3, fontFace: BODY, fontSize: 10, color: K.ink3, align: "right" },
});

// ---------------------------------------------------------------- helpers
const pngSize = (f) => { const b = fs.readFileSync(R(f)); return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) }; };
const T = (s, text, o) => s.addText(text, { isTextBox: true, margin: 0, fontFace: BODY, fontSize: 16, color: K.ink, valign: "top", ...o });
const box = (s, x, y, w, h, o = {}) => s.addShape(pres.shapes.ROUNDED_RECTANGLE, {
  x, y, w, h, rectRadius: o.r ?? 0.12, fill: { color: o.fill || K.bg, transparency: o.tr || 0 },
  line: { color: o.line || K.line, width: o.lw ?? 1 }, shadow: o.shadow ? { type: "outer", color: "1F2A37", opacity: 0.12, blur: 10, offset: 3, angle: 90 } : undefined,
  objectName: o.name,
});
const circle = (s, x, y, d, color, tr, name) => s.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color, transparency: tr }, line: { color, width: 0, transparency: 100 }, objectName: name });
const bullets = (items, o = {}) => items.map((t, j) => ({ text: t, options: { bullet: { indent: 18 }, breakLine: j < items.length - 1, ...o } }));

let N = 0; const TOTAL = 17;
function drift(s, i) {
  // three soft circles; their positions follow smooth curves, so Morph makes them float between slides
  circle(s, 8.4 + 2.6 * Math.cos(i * 0.7), -3.2 + 1.4 * Math.sin(i * 0.9), 6.4, K.blue, 90, "!!blob blue");
  circle(s, -2.6 + 1.8 * Math.sin(i * 0.6), 3.6 + 1.2 * Math.cos(i * 0.8), 5.0, K.green, 91, "!!blob green");
  circle(s, 4.5 + 3.4 * Math.cos(i * 0.5 + 1), 5.6 + 0.8 * Math.sin(i * 1.1), 3.8, K.orange, 92, "!!blob orange");
}
function progress(s, i) {
  s.addShape(pres.shapes.RECTANGLE, { x: 0, y: 0, w: Math.max(0.05, W * i / TOTAL), h: 0.07, fill: { color: K.blue }, line: { color: K.blue, width: 0 }, objectName: "!!progress" });
}
function slide(kicker, title, opts = {}) {
  N += 1;
  const s = pres.addSlide({ masterName: "Base" });
  if (!opts.noDrift) drift(s, N);
  progress(s, Math.min(N, TOTAL));
  if (kicker) T(s, kicker.toUpperCase(), { x: M, y: 0.38, w: 8, h: 0.3, fontSize: 12, bold: true, color: opts.kc || K.blue, charSpacing: 2, objectName: "!!kicker" });
  if (title) T(s, title, { x: M, y: 0.7, w: opts.tw || 12.1, h: 0.75, fontFace: HEAD, fontSize: 28, color: K.ink, objectName: "!!title" });
  return s;
}
// the gap meter: track = 25 pp
function meter(s, gap, x = 9.75, y = 0.42) {
  const tw = 2.95, col = gap > 15 ? K.orange : K.green;
  T(s, "Largest admit-rate gap", { x, y, w: tw, h: 0.26, fontSize: 11, color: K.ink2, objectName: "!!meter label" });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: y + 0.32, w: tw, h: 0.2, rectRadius: 0.1, fill: { color: "E9EDF2" }, line: { color: "E9EDF2", width: 0 }, objectName: "!!meter track" });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: y + 0.32, w: tw * gap / 25, h: 0.2, rectRadius: 0.1, fill: { color: col }, line: { color: col, width: 0 }, objectName: "!!meter fill" });
  T(s, `${gap.toFixed(1)} pp`, { x: x + tw - 1.2, y: y - 0.04, w: 1.2, h: 0.32, fontFace: HEAD, fontSize: 15, color: col, align: "right", objectName: "!!meter value" });
}
function image(s, file, x, y, w, name, o = {}) {
  const { w: pw, h: ph } = pngSize(file);
  const h = w * ph / pw;
  if (o.card) box(s, x - 0.12, y - 0.12, w + 0.24, h + 0.24, { fill: K.bg, line: K.line, shadow: true, name: o.card });
  s.addImage({ path: R(file), x, y, w, h, objectName: name, altText: o.alt || "" });
  return h;
}
const chip = (s, x, y, w, text, fill, color, name, o = {}) => {
  box(s, x, y, w, o.h || 0.36, { fill, line: fill, r: 0.18, name: name && name + " chip" });
  T(s, text, { x, y, w, h: o.h || 0.36, fontSize: o.size || 12, bold: true, color, align: "center", valign: "middle", objectName: name && name + " text" });
};

// the four approaches: one card each, reused (same names) on slides 4, 5, 6 and 7
const APPROACH = [
  { key: "rules", name: "Symbolic rules", tag: "IF–THEN rules from a decision tree", col: K.grey },
  { key: "nn", name: "Neural network", tag: "Layers of weighted units", col: K.grey },
  { key: "ga", name: "Genetic algorithm", tag: "Evolves a population of solutions", col: K.grey },
  { key: "ens", name: "Ensemble", tag: "Boosting + forest + logistic, averaged", col: K.grey },
];
function approachCard(s, a, x, y, w, h, o = {}) {
  box(s, x, y, w, h, { fill: o.fill || K.bg, line: o.line || K.line, lw: o.lw || 1, shadow: o.shadow, name: `!!card ${a.key}` });
  T(s, o.title || a.name, { x: x + 0.2, y: y + (o.ty ?? 0.2), w: w - 0.4, h: o.th || 0.45, fontFace: HEAD, fontSize: o.size || 19,
    color: o.tc || K.ink, align: o.align || "left", valign: o.valign || "top", objectName: `!!card ${a.key} name` });
}

// ================================================================= 1. title
let s = slide(null, null);
T(s, "CS-370 ARTIFICIAL INTELLIGENCE  ·  COMPLEX ENGINEERING PROBLEM", { x: M, y: 1.25, w: 9, h: 0.35, fontSize: 13, bold: true, color: K.blue, charSpacing: 2, objectName: "!!kicker" });
T(s, "Fair, explainable and human-led:\nAI for university admissions\nand scholarships", { x: M, y: 1.75, w: 8.4, h: 2.5, fontFace: HEAD, fontSize: 40, color: K.ink, objectName: "!!title" });
T(s, "Which AI approach should a university trust with life-changing decisions, and what has to surround it?", { x: M, y: 4.35, w: 7.4, h: 0.8, fontSize: 18, color: K.ink2 });
T(s, [
  { text: "Syed Muhammad Ali Jawwad", options: { bold: true } }, { text: "   510557", options: { color: K.blue, breakLine: true } },
  { text: "Muhammad Aashir Aslam", options: { bold: true } }, { text: "   506616", options: { color: K.blue, breakLine: true } },
  { text: "Ameer Usman", options: { bold: true } }, { text: "   509042", options: { color: K.blue } },
], { x: M, y: 5.35, w: 6, h: 1.2, fontSize: 16, paraSpaceAfter: 4, objectName: "!!names" });
[[K.blue, K.blueL, "AI models"], [K.green, K.greenL, "Safeguards"], [K.orange, K.orangeL, "People decide"]].forEach(([c, l, t], i) => {
  box(s, 9.55, 1.75 + i * 1.35, 3.1, 1.05, { fill: l, line: c, lw: 1.5, r: 0.16, name: `!!legend ${i}` });
  T(s, t, { x: 9.55, y: 1.75 + i * 1.35, w: 3.1, h: 1.05, fontFace: HEAD, fontSize: 20, color: c, align: "center", valign: "middle", objectName: `!!legend ${i} text` });
});
s.addNotes(`[JAWWAD, about 30 s]
Good morning. We are Jawwad, Aashir and Usman. Our problem: a university wants AI help to screen thousands of admission and scholarship applications.
The three colours on the right are the colour code for the whole talk: blue is the AI, green is a safeguard, orange is a person. You will see that the orange part always has the last word.
Plan: I cover the problem and compare the four AI approaches. Aashir shows what we found, our design and the safeguards. Usman covers the architecture, the risks, and why we accept a small loss of accuracy.`);

// ================================================================= 2. why high-risk
s = slide("The problem", "Why admission AI is a high-risk system");
[[K.orange, "2020", "UK A-level algorithm", "Downgraded students from historically weaker schools. Withdrawn after national protests."],
 [K.blue, "2024", "EU AI Act", "AI used for admission to education is classed as high-risk: risk management, data governance, human oversight and transparency are required."],
 [K.green, "Pakistan", "Data-protection law", "Draft PDPB and GDPR: sensitive data, consent, and limits on decisions made solely by a machine (GDPR Art. 22)."]].forEach(([c, big, h, b], i) => {
  const x = M + i * 4.1;
  box(s, x, 1.85, 3.85, 3.3, { fill: K.bg, shadow: true, name: `!!why ${i}` });
  s.addShape(pres.shapes.RECTANGLE, { x, y: 1.85, w: 0.09, h: 3.3, fill: { color: c }, line: { color: c, width: 0 } });
  T(s, big, { x: x + 0.35, y: 2.05, w: 3.3, h: 0.6, fontFace: HEAD, fontSize: 28, color: c });
  T(s, h, { x: x + 0.35, y: 2.7, w: 3.3, h: 0.4, fontFace: HEAD, fontSize: 18 });
  T(s, b, { x: x + 0.35, y: 3.2, w: 3.3, h: 1.8, fontSize: 15, color: K.ink2 });
});
box(s, M, 5.45, 12.1, 1.15, { fill: K.blueL, line: K.blueL, name: "!!banner" });
T(s, [{ text: "Hard parts of our data:  ", options: { bold: true, color: K.blueD } },
  { text: "biased past decisions as labels  ·  proxies for income  ·  missing records (more often for poorer applicants)  ·  only 8% get scholarships  ·  small rural and low-income groups", options: { color: K.ink } }],
  { x: M + 0.3, y: 5.45, w: 11.5, h: 1.15, fontSize: 15, valign: "middle", objectName: "!!banner text" });
s.addNotes(`[JAWWAD, about 1 min]
This is not a normal classification problem. In 2020 the UK used an algorithm to award A-level grades; it downgraded students from schools that had done badly in the past, and it was withdrawn after protests. That is exactly the failure we must avoid.
The EU AI Act now lists AI for admission to education as high-risk. In Pakistan the draft Personal Data Protection Bill, and the GDPR as a benchmark, restrict how sensitive data is used, and GDPR Article 22 limits decisions made solely by a machine.
The bottom line lists what makes our data hard: the only labels are past decisions, which carry old bias; fields like private school stand in for income; poorer applicants have more missing data; scholarships are rare.`);

// ================================================================= 3. data and testing
s = slide("Our evidence", "5,000 synthetic applicants with known, built-in bias");
box(s, M, 1.8, 5.6, 4.85, { fill: K.bg, shadow: true, name: "!!data card" });
T(s, "How the data was built", { x: M + 0.35, y: 2.0, w: 5, h: 0.4, fontFace: HEAD, fontSize: 18 });
T(s, bullets([
  "18 fields: grades, entry test, essay, references, activities, income, region, gender…",
  "True ability is the same in every group",
  "Poorer and rural applicants score a bit lower: same ability, fewer resources",
  "Past decisions add a direct penalty for low income, rural origin and gender",
  "5–12% of values missing",
]), { x: M + 0.35, y: 2.55, w: 5.0, h: 3.9, fontSize: 15, color: K.ink2, paraSpaceAfter: 8 });
T(s, "Past admit rates (built-in bias)", { x: 6.7, y: 1.8, w: 6, h: 0.4, fontFace: HEAD, fontSize: 18 });
[["Low income", 17.5, K.orange], ["High income", 55.1, K.grey], ["Rural", 20.1, K.orange], ["Urban", 41.4, K.grey]].forEach(([l, v, c], i) => {
  const y = 2.35 + i * 0.55;
  T(s, l, { x: 6.7, y, w: 1.55, h: 0.4, fontSize: 15, valign: "middle" });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 8.3, y: y + 0.07, w: 3.6 * v / 60, h: 0.28, rectRadius: 0.06, fill: { color: c }, line: { color: c, width: 0 } });
  T(s, `${v}%`, { x: 8.4 + 3.6 * v / 60, y, w: 0.9, h: 0.4, fontSize: 14, bold: true, valign: "middle" });
});
T(s, "…while about 35% of every group is truly qualified.", { x: 6.7, y: 4.6, w: 6, h: 0.35, fontSize: 14, italic: true, color: K.ink2 });
[["Agreement with past decisions", "the usual score; rewards copying bias", K.grey, K.greyL], ["Accuracy against true qualification", "only possible because the data is synthetic", K.blue, K.blueL]].forEach(([h, b, c, l], i) => {
  const x = 6.7 + i * 3.08;
  box(s, x, 5.15, 2.95, 1.5, { fill: l, line: c, name: `!!acc ${i}` });
  T(s, h, { x: x + 0.2, y: 5.28, w: 2.6, h: 0.65, fontFace: HEAD, fontSize: 15, color: i ? K.blueD : K.ink });
  T(s, b, { x: x + 0.2, y: 5.95, w: 2.6, h: 0.6, fontSize: 13, color: K.ink2 });
});
s.addNotes(`[JAWWAD, about 1 min]
No public admission dataset contains the sensitive fields needed to measure fairness, so we generated 5,000 synthetic applicants. We built the bias in on purpose: true ability is identical in every group, but measured scores and past decisions disadvantage poorer, rural and female applicants. In the past data, only 17.5% of low-income applicants were admitted against 55% of high-income ones.
Because we generated it, we know who is truly qualified. So we report two accuracies: agreement with past decisions, which is what a normal project would report, and accuracy against true qualification, which tells us whether the model is actually right. Keep that difference in mind: it is the key to our argument.
Fairness is the admit-rate gap between groups, in percentage points.`);

// ================================================================= 4. four approaches
s = slide("Part A · Four approaches", "Four ways to build the recommender");
const DESC = {
  rules: ["Learns readable rules, e.g.", "IF HSSC > 74.5 AND test > 60.8 THEN admit", "15 rules, depth-4 tree"],
  nn: ["Multilayer perceptron, trained by backpropagation", "Learns interactions between fields", "2 hidden layers, 1,345 weights"],
  ga: ["Selection, crossover, mutation", "We use it to choose fields and the cut-off", "50 chromosomes × 40 generations"],
  ens: ["Averages three different models so errors cancel", "Gradient boosting, random forest (300 trees), logistic", "~500 trees in total"],
};
APPROACH.forEach((a, i) => {
  const x = M + i * 3.05, w = 2.85;
  approachCard(s, a, x, 1.85, w, 4.75, { shadow: true, th: 0.85, size: 21, ty: 0.3 });
  T(s, String(i + 1).padStart(2, "0"), { x: x + 0.2, y: 2.95, w: 1, h: 0.5, fontFace: HEAD, fontSize: 26, color: K.blue });
  T(s, bullets(DESC[a.key]), { x: x + 0.2, y: 3.6, w: w - 0.4, h: 2.8, fontSize: 14, color: K.ink2, paraSpaceAfter: 8 });
});
s.addNotes(`[JAWWAD, about 1 min]
The brief asks us to analyse four approaches.
One, symbolic learning: rules a person can read. We learned them with a depth-4 decision tree, which gives 15 rules.
Two, a neural network: a multilayer perceptron with 1,345 weights. Powerful, but a black box.
Three, a genetic algorithm. Note this is an optimiser, not a predictor: we use it to search which fields a model may use and where to put the cut-off.
Four, an ensemble: gradient boosting, a random forest and a logistic regression, averaged.
Watch these four cards: they come back.`);

// ================================================================= 5. comparison grid (cards morph into column heads)
s = slide("Part A · Comparison", "No approach wins on every criterion");
const RATE = { g: [K.greenL, K.greenD], m: ["FFF4D6", "8A5D00"], p: [K.orangeL, K.orangeD] };
const ROWS = [
  ["Accuracy", [["Medium · 85.5%", "m"], ["High · 89.2%", "g"], ["High · 90.0%", "g"], ["Highest · 90.2%", "g"]]],
  ["Explainability", [["Very high", "g"], ["Low: black box", "p"], ["High: field list", "g"], ["Medium: needs tools", "m"]]],
  ["Data & compute", [["Low needs", "g"], ["High needs", "p"], ["Medium · slow (~10 s)", "m"], ["Medium", "m"]]],
  ["Missing / noisy / rare", [["Weak · −8.4 pp", "p"], ["Medium · F1 0.60", "m"], ["Medium · F1 0.70", "m"], ["Strong · F1 0.72", "g"]]],
  ["High-stakes fit", [["Policy gate only", "m"], ["Poor: can't contest", "p"], ["Good: design tool", "g"], ["Good with safeguards", "g"]]],
];
const CX = 3.05, CW = 2.4;
APPROACH.forEach((a, i) => approachCard(s, a, CX + i * (CW + 0.12), 1.7, CW, 0.62, { fill: K.blueL, line: K.blue, size: 15, ty: 0, th: 0.62, align: "center", valign: "middle", tc: K.blueD }));
ROWS.forEach(([crit, cells], r) => {
  const y = 2.48 + r * 0.86;
  if (r % 2 === 0) box(s, M, y - 0.06, 12.1, 0.8, { fill: K.panel, line: K.panel, r: 0.08 });
  T(s, crit, { x: M + 0.15, y, w: 2.3, h: 0.68, fontFace: HEAD, fontSize: 15, valign: "middle" });
  cells.forEach(([t, k], i) => chip(s, CX + i * (CW + 0.12) + 0.08, y + 0.12, CW - 0.16, t, RATE[k][0], RATE[k][1], null, { h: 0.44, size: 13 }));
});
T(s, "Green = strength, yellow = mixed, orange = weakness. Measured on 1,000 test applicants; accuracy = agreement with past decisions.", { x: M, y: 6.82 - 0.1, w: 12, h: 0.3, fontSize: 11, color: K.ink3 });
s.addNotes(`[JAWWAD, about 1.5 min]
Here are the four approaches on the brief's five criteria, with our measured numbers.
Accuracy: the ensemble is highest at 90.2%, rules lowest at 85.5%.
Explainability is the mirror image: rules are fully readable, the neural network not at all.
Data and compute: rules need almost nothing; the network needs lots of clean data; the GA is the slowest because it fits many models.
Messy data: rules break worst when data is missing, minus 8.4 points; the ensemble is the most robust, and with class weighting it was best on the rare scholarship class, F1 0.72.
High-stakes fit: a neural network is hard to explain or contest, so it is a poor decision-maker here.
So no single approach wins. That is my part. Aashir will show the most important finding.`);

// ================================================================= 6. key finding (cards shrink into result chips; meter appears)
s = slide("Key finding", "Tuned for accuracy, all four copied the bias", { tw: 9 });
meter(s, 21.8);
image(s, "experiment/results/figures/fig_tradeoff.png", M + 0.12, 1.8, 8.0, "!!tradeoff", { card: "!!tradeoff card", alt: "Trade-off chart: four approaches cluster at gaps of 17 to 22 points; our hybrid sits at 8.9" });
T(s, "Income gap in admit rates", { x: 9.3, y: 1.75, w: 3.5, h: 0.35, fontFace: HEAD, fontSize: 15 });
const GAPS = { rules: "17.0", nn: "21.3", ga: "20.6", ens: "21.8" };
APPROACH.forEach((a, i) => {
  const y = 2.2 + i * 0.78;
  approachCard(s, a, 9.3, y, 3.4, 0.62, { fill: K.bg, line: K.line, size: 14, ty: 0, th: 0.62, valign: "middle", title: a.name });
  T(s, `${GAPS[a.key]} pp`, { x: 11.3, y, w: 1.25, h: 0.62, fontFace: HEAD, fontSize: 16, color: K.orange, align: "right", valign: "middle" });
});
box(s, 9.3, 5.4, 3.4, 1.25, { fill: K.orangeL, line: K.orange, name: "!!finding" });
T(s, "Qualified low-income applicants were admitted up to 38.6 pp less often.", { x: 9.45, y: 5.45, w: 3.1, h: 1.15, fontSize: 14, color: K.orangeD, valign: "middle" });
s.addNotes(`[AASHIR, about 1 min]
Thank you, Jawwad. This is our most important finding. When each approach is tuned for accuracy alone, all four copy the historical bias. Admit-rate gaps between income groups are 17 to 22 points. Even among truly qualified applicants, low-income students are admitted up to 38.6 points less often with the ensemble.
The meter at the top right tracks the largest gap from now on: it starts at 21.8 points.
In the chart, the grey dots are the four approaches. The blue dot is our design, which I will show next. On the right panel you can see the important thing: moving to our design lowers agreement with past decisions slightly, but raises accuracy against the truth.
The genetic algorithm even picked gender and income band as inputs when it was told to maximise accuracy: an optimiser optimises whatever you tell it to.`);

// ================================================================= 7. hybrid (3 cards merge into a pipeline, NN drops out)
s = slide("Part A · Our choice", "A hybrid: rules + genetic algorithm + ensemble", { tw: 9 });
meter(s, 21.8);
const PIPE = [
  [APPROACH[0], "1  Rules gate", ["Published minimums: HSSC ≥ 50%, test ≥ 33", "Missing value → a human, never a fail"]],
  [APPROACH[2], "2  GA picks fields", ["Searches only non-sensitive fields", "Fitness = accuracy − λ × gap, seat limit", "Kept 4: matric, HSSC, test, reference"]],
  [APPROACH[3], "3  Reweighed ensemble", ["Groups balanced in training", "Fairness-aware cut-off", "Top reasons + \"what would change it\""]],
];
PIPE.forEach(([a, title, pts], i) => {
  const x = M + i * 3.75, w = 3.35;
  approachCard(s, a, x, 1.85, w, 3.25, { fill: K.blueL, line: K.blue, lw: 1.5, title, tc: K.blueD, size: 18 });
  T(s, bullets(pts), { x: x + 0.2, y: 2.5, w: w - 0.4, h: 2.5, fontSize: 14, color: K.ink, paraSpaceAfter: 8 });
  if (i < 2) s.addShape(pres.shapes.RIGHT_ARROW, { x: x + w + 0.07, y: 3.3, w: 0.26, h: 0.36, fill: { color: K.blue }, line: { color: K.blue, width: 0 } });
});
s.addShape(pres.shapes.RIGHT_ARROW, { x: M + 2 * 3.75 + 3.35 + 0.07, y: 3.3, w: 0.26, h: 0.36, fill: { color: K.orange }, line: { color: K.orange, width: 0 } });
box(s, 11.95, 1.85, 0.78, 3.25, { fill: K.orangeL, line: K.orange, lw: 1.5, name: "!!human" });
T(s, "Human decides", { x: 11.95, y: 1.85, w: 0.78, h: 3.25, fontFace: HEAD, fontSize: 15, color: K.orangeD, align: "center", valign: "middle", vert: "vert270" });
[["Admit", K.bg, K.blueD], ["Review", K.blue, "FFFFFF"], ["Not recommended", K.bg, K.blueD]].forEach(([t, f, c], i) => {
  box(s, M + 7.5 + i * 1.18 - (i === 2 ? 0 : 0), 5.25, i === 2 ? 1.6 : 1.08, 0.42, { fill: f, line: K.blue, r: 0.2 });
  T(s, t, { x: M + 7.5 + i * 1.18, y: 5.25, w: i === 2 ? 1.6 : 1.08, h: 0.42, fontSize: 12, bold: true, color: c, align: "center", valign: "middle" });
});
approachCard(s, APPROACH[1], M, 5.85, 6.6, 0.85, { fill: K.greyL, line: K.line, title: "Neural network: not used — no accuracy gain here, and a black box that applicants cannot contest", size: 14, ty: 0, th: 0.85, valign: "middle", tc: K.ink2 });
s.addNotes(`[AASHIR, about 1.5 min]
Since no approach is enough alone, we combine the strengths of three, and you can see three of the cards join into one pipeline.
Step one, the rules gate: the university's published minimums, applied exactly and publicly. A missing value never fails an applicant; it sends the case to a person.
Step two, the genetic algorithm chooses which fields the model may use. It can only search non-sensitive fields, and its fitness is accuracy minus lambda times the largest gap, under the fixed number of seats. It kept just four fields, so the model is also easier to explain.
Step three, the ensemble, trained with Kamiran–Calders reweighing so each group counts equally, and a fairness-aware cut-off. Every result comes with its top reasons and a counterfactual.
The output is a recommendation, never a decision: a human decides.
And the neural-network card dropped out: on this kind of data it gave no accuracy gain, and an opaque model is hard for an applicant to challenge.`);

// ================================================================= 8. fairness ladder (meter shrinks)
s = slide("Part B · Effect of each safeguard", "Each safeguard shrinks the gap", { tw: 9 });
meter(s, 8.9);
const LADDER = [["All fields (most accurate)", 21.8, 90.2, 86.4], ["Remove sensitive fields", 17.0, 89.3, 87.3], ["+ GA fair field choice", 9.5, 87.7, 90.9], ["+ Reweighing", 9.1, 88.0, 90.8], ["+ Rules gate & fair cut-off", 8.9, 88.0, 90.2]];
T(s, "Largest admit-rate gap (pp)", { x: 3.85, y: 1.75, w: 4, h: 0.35, fontSize: 13, color: K.ink2 });
T(s, "Agree with past", { x: 9.55, y: 1.75, w: 1.6, h: 0.35, fontSize: 13, color: K.ink2, align: "center" });
T(s, "Accuracy vs truth", { x: 11.15, y: 1.75, w: 1.6, h: 0.35, fontSize: 13, color: K.blueD, bold: true, align: "center" });
LADDER.forEach(([l, gap, past, truth], i) => {
  const y = 2.2 + i * 0.86, last = i === LADDER.length - 1;
  if (last) box(s, M - 0.1, y - 0.1, 12.3, 0.8, { fill: K.blueL, line: K.blueL, r: 0.1 });
  T(s, l, { x: M, y, w: 3.15, h: 0.6, fontSize: 15, bold: last, valign: "middle" });
  const col = gap > 15 ? K.orange : K.green;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 3.85, y: y + 0.12, w: 5.0 * gap / 25, h: 0.36, rectRadius: 0.08, fill: { color: col }, line: { color: col, width: 0 }, objectName: `!!ladder ${i}` });
  T(s, gap.toFixed(1), { x: 3.95 + 5.0 * gap / 25, y, w: 0.8, h: 0.6, fontFace: HEAD, fontSize: 15, valign: "middle" });
  T(s, `${past.toFixed(1)}%`, { x: 9.55, y, w: 1.6, h: 0.6, fontSize: 16, color: K.ink2, align: "center", valign: "middle" });
  T(s, `${truth.toFixed(1)}%`, { x: 11.15, y, w: 1.6, h: 0.6, fontFace: HEAD, fontSize: 16, color: K.blueD, align: "center", valign: "middle" });
});
T(s, "Admit rate stays inside the seat limit (29–32%). Hybrid gaps: income 6.6, rural 8.9, gender −3.7 pp. Four-fifths ratio 0.45 → 0.72 (passes at 0.80).", { x: M, y: 6.62, w: 12, h: 0.3, fontSize: 12, color: K.ink3 });
s.addNotes(`[AASHIR, about 1 min]
Here we start from the most accurate model and add one safeguard at a time, and the meter at the top shrinks with it.
Removing the sensitive fields helps a little, 21.8 to 17, because other fields still act as proxies for income. The big step is the genetic algorithm's fair field choice, down to 9.5, because it drops proxies such as private school and English score. Reweighing and the fair cut-off bring it to 8.9.
We also check the four-fifths rule: each group's admit rate should be at least 80 percent of the highest group's. The worst group's ratio rises from 0.45 to 0.72: a big improvement, but not yet a pass. Usman will come back to that.
Agreement with past decisions falls only from 90.2 to 88 percent, and accuracy against the truth goes up from 86.4 to 90.2. Usman will come back to why that matters.`);

// ================================================================= 9. ethical issues ranked
s = slide("Part B · Ethical issues", "What could go wrong, ranked by severity", { kc: K.greenD, tw: 9 });
meter(s, 8.9);
const ISSUES = [
  ["Discrimination through historical bias and proxies", "Harms life chances of groups that are already disadvantaged; present in every baseline", "Critical", K.orange],
  ["Automation bias", "Reviewers rubber-stamp the score, so nobody is truly accountable", "High", K.orange],
  ["Privacy of financial and sensitive data", "Income, disability and family data could leak or be misused", "High", K.orange],
  ["Opacity towards applicants", "A rejection nobody can explain cannot be challenged", "Medium", K.yellow],
  ["Exclusion of missing or non-standard records", "Other exam boards, gap years, incomplete forms", "Medium", K.yellow],
  ["Drift and gaming", "Applicant pools and behaviour change over time", "Medium", K.yellow],
];
ISSUES.forEach(([h, b, sev, c], i) => {
  const y = 1.75 + i * 0.84;
  box(s, M, y, 12.1, 0.72, { fill: K.bg, line: K.line, name: `!!issue ${i}` });
  T(s, String(i + 1), { x: M + 0.2, y, w: 0.5, h: 0.72, fontFace: HEAD, fontSize: 22, color: K.green, valign: "middle" });
  T(s, h, { x: M + 0.8, y, w: 4.6, h: 0.72, fontFace: HEAD, fontSize: 15, valign: "middle" });
  T(s, b, { x: M + 5.4, y, w: 5.2, h: 0.72, fontSize: 14, color: K.ink2, valign: "middle" });
  chip(s, M + 10.75, y + 0.18, 1.15, sev, sev === "Medium" ? "FFF4D6" : K.orangeL, sev === "Medium" ? "8A5D00" : K.orangeD, null);
});
s.addNotes(`[AASHIR, about 1 min]
Before choosing safeguards we ranked the ethical issues. Number one is discrimination through historical bias and proxies: it is the most severe, because it affects life chances of groups that are already disadvantaged, and the most likely, because we saw it in every baseline model.
Second is automation bias: if reviewers just accept the score, a human is in the loop only on paper.
Third, privacy: we hold income, disability and family data.
Then opacity, exclusion of applicants with unusual or missing records, and drift over time. Each issue maps to safeguards on the next slide.`);

// ================================================================= 10. seven principles
s = slide("Part B · Safeguards", "Seven principles, each with two safeguards", { kc: K.greenD, tw: 9 });
meter(s, 8.9);
const PRIN = [
  ["Fairness", "No sensitive fields as inputs; GA drops proxies; reweighing; four-fifths (0.80) alert", "Ethics board reviews every alert; yearly audit"],
  ["Privacy", "Minimal fields; encryption; sensitive vault; access log", "Impact assessment; deletion after a set time; DPO"],
  ["Transparency", "AI-use notice on the form; public model card", "Applicants can ask which data was used"],
  ["Explainability", "Top reasons + \"what would change it\" for every score", "Every letter states the main reasons"],
  ["Accountability", "Audit log: model version, reviewer, override reason", "A named member signs each decision"],
  ["Human oversight", "Flagged cases + 10% random sample reviewed", "Override rate tracked; appeals to a new reviewer"],
  ["Inclusiveness", "Missing ≠ fail; grades converted across boards", "Urdu + English forms; help centres; fee waivers"],
];
PRIN.forEach(([h, tech, org], i) => {
  const col = i % 4, row = Math.floor(i / 4);
  const w = 2.92, x = M + col * (w + 0.14) + (row ? (w + 0.14) / 2 : 0), y = 1.75 + row * 2.6;
  box(s, x, y, w, 2.45, { fill: K.bg, line: K.green, lw: 1.25, shadow: true, name: `!!prin ${i}` });
  T(s, h, { x: x + 0.2, y: y + 0.15, w: w - 0.4, h: 0.4, fontFace: HEAD, fontSize: 17, color: K.greenD });
  T(s, [{ text: "Tech  ", options: { bold: true, color: K.blueD } }, { text: tech, options: { breakLine: true } },
    { text: "People  ", options: { bold: true, color: K.orangeD } }, { text: org }],
  { x: x + 0.2, y: y + 0.62, w: w - 0.4, h: 1.75, fontSize: 13, color: K.ink2, paraSpaceAfter: 8 });
});
s.addNotes(`[AASHIR, about 1.5 min]
For every principle in the brief we have both a technical safeguard, in blue, and an organisational one, in orange, because technology alone cannot be accountable.
Fairness: sensitive fields are never inputs, the GA removes proxies, and if any group's admit rate falls below 80 percent of the highest group's, the four-fifths rule from US employment law, an alert fires and the model update is blocked until the ethics board reviews it.
Privacy: minimal data, encryption, and the sensitive fields in a separate vault that only the fairness monitor can read.
Transparency and explainability: applicants are told the AI is used, and every decision letter carries the main reasons and what would change the outcome.
Accountability: everything is logged, and a named committee member signs each decision.
Human oversight: all flagged cases plus a random sample are reviewed, and we monitor the override rate to catch rubber-stamping.
Inclusiveness: missing data never fails anyone, forms are in Urdu and English, and there are help centres and fee waivers.`);

// ================================================================= 11–13. architecture, then zoom (same image name)
const ARCH = "diagrams/architecture.png";
const A = pngSize(ARCH), AR = A.h / A.w;
s = slide("Part C · Architecture", "How it fits together: AI recommends, people decide");
{
  const w = 8.3, h = w * AR, x = (W - w) / 2;
  box(s, x - 0.12, 1.55 - 0.12, w + 0.24, h + 0.24, { fill: K.bg, line: K.line, shadow: true, name: "!!arch card" });
  s.addImage({ path: R(ARCH), x, y: 1.55, w, h, objectName: "!!arch", altText: "System architecture with Part C items 1 to 6" });
}
s.addNotes(`[AASHIR, about 1 min]
This is the whole architecture; the numbered badges are the six components the brief asks for in Part C.
The main flow runs left to right: applicant data, preprocessing, the AI decision support in blue, then human review and the final decision in orange.
Green wraps everything: privacy along the top, fairness monitoring along the bottom, and explainability feeding reasons to the reviewers. The dashed line on the left is important: gender, income, region, disability and age go only to the fairness monitor, never into the model.
Usman will now zoom into the parts that make it trustworthy.`);

function zoomSlide(kicker, title, region, place) {
  // region = [x0, y0, x1, y1] as fractions of the diagram; place = [x, y, w] where that region should land on the slide
  const s = slide(kicker, title, { noDrift: true, kc: K.greenD });
  const [fx0, fy0, fx1] = region, [px, py, pw] = place;
  const iw = pw / (fx1 - fx0), ih = iw * AR;
  s.addImage({ path: R(ARCH), x: px - fx0 * iw, y: py - fy0 * ih, w: iw, h: ih, objectName: "!!arch", altText: "Zoomed part of the architecture" });
  // header band covers whatever of the zoomed image runs under the title
  s.addShape(pres.shapes.RECTANGLE, { x: 0, y: 0, w: W, h: 1.5, fill: { color: K.bg }, line: { color: K.bg, width: 0 } });
  progress(s, N);
  T(s, kicker.toUpperCase(), { x: M, y: 0.38, w: 8, h: 0.3, fontSize: 12, bold: true, color: K.greenD, charSpacing: 2, objectName: "!!kicker" });
  T(s, title, { x: M, y: 0.7, w: 12, h: 0.75, fontFace: HEAD, fontSize: 28, objectName: "!!title" });
  return s;
}
function zoomFooter(s) {
  s.addShape(pres.shapes.RECTANGLE, { x: 0, y: 6.98, w: W, h: H - 6.98, fill: { color: K.bg }, line: { color: K.bg, width: 0 } });
  T(s, STAMP, { x: M, y: 7.05, w: 8, h: 0.3, fontSize: 10, color: K.ink3, valign: "middle" });
}

// 12. privacy zoom: the top band fills the width, a panel covers the rest
s = zoomSlide("Part C · Zoom: privacy", "Privacy wraps the whole pipeline", [0.025, 0.06, 0.99, 0.24], [0.35, 1.6, 12.6]);
s.addShape(pres.shapes.RECTANGLE, { x: 0, y: 4.05, w: W, h: H - 4.05, fill: { color: K.bg }, line: { color: K.bg, width: 0 } });
[["Sensitive vault", "Gender, income, region, disability and age are stored apart. Only the fairness monitor reads them; the model never sees them."],
 ["The law we follow", "Pakistan's draft Personal Data Protection Bill, with GDPR as the benchmark: consent, minimal data, special-category data, impact assessment."],
 ["Who holds the key", "Role-based access with an access log; a named data-protection officer; data deleted after the retention period."]].forEach(([h, b], i) => {
  const x = M + i * 4.1;
  box(s, x, 4.3, 3.85, 2.4, { fill: K.greenL, line: K.green, name: `!!zoomcard ${i}` });
  T(s, h, { x: x + 0.25, y: 4.45, w: 3.4, h: 0.4, fontFace: HEAD, fontSize: 17, color: K.greenD });
  T(s, b, { x: x + 0.25, y: 4.95, w: 3.4, h: 1.7, fontSize: 14, color: K.ink2 });
});
zoomFooter(s);
s.addNotes(`[USMAN, about 1 min]
Thank you, Aashir. Let's zoom in. First, privacy, the band across the top: consent with a clear notice that AI is used, collecting only the fields we need, encryption, the separate vault, role-based access with a log, and deletion after a set time.
We follow Pakistan's draft Personal Data Protection Bill and use the GDPR as the benchmark, which treats this kind of data as special-category and requires an impact assessment before launch.
The key design choice is the vault: the fairness monitor needs to know an applicant's group to measure gaps, but the model never does.`);

// 13. human review zoom: the right-hand people column, with a panel on the left
s = zoomSlide("Part C · Zoom: oversight and accountability", "People make, sign and answer for every decision", [0.715, 0.28, 0.99, 0.79], [8.0, 1.65, 4.75]);
s.addShape(pres.shapes.RECTANGLE, { x: 0, y: 1.5, w: 8.12, h: 5.5, fill: { color: K.bg }, line: { color: K.bg, width: 0 } });
s.addShape(pres.shapes.RECTANGLE, { x: 8.0, y: 6.45, w: 0.6, h: 0.55, fill: { color: K.bg }, line: { color: K.bg, width: 0 } }); // hides a cut-off label
const OVR = [
  ["Who reviews", "Every case with missing key data or a score near the cut-off (16.4% of applicants), plus a 10% random sample"],
  ["Real oversight", "Reviewers see reasons, not just a score; they can override, with the reason logged; the override rate is watched"],
  ["Who answers", "A named committee member signs each decision. The admissions director owns the system; the ethics board approves model changes"],
  ["Right to appeal", "Within 14 days, re-checked by a different reviewer; appeal outcomes feed the fairness monitor"],
];
OVR.forEach(([h, b], i) => {
  const y = 1.7 + i * 1.28;
  box(s, M, y, 6.85, 1.12, { fill: K.orangeL, line: K.orange, name: `!!zoomcard ${i}` });
  T(s, h, { x: M + 0.25, y: y + 0.1, w: 6.4, h: 0.35, fontFace: HEAD, fontSize: 16, color: K.orangeD });
  T(s, b, { x: M + 0.25, y: y + 0.45, w: 6.4, h: 0.62, fontSize: 13, color: K.ink2 });
});
zoomFooter(s);
s.addNotes(`[USMAN, about 1.5 min]
Now the part the brief cares about most: human oversight and accountability, the orange column.
Who reviews: every case with missing key data or a score close to the cut-off, about 16% of applicants in our test, plus a random 10% of the rest so that clear cases are also checked.
Is the oversight real? Reviewers see the reasons, not just a number, they can override with a logged reason, and we watch the override rate: if nobody ever disagrees with the AI, that is a warning sign of automation bias.
Who answers: a named committee member signs every decision. The admissions director owns the system and the ethics board approves any model change. So responsibility always lands on a person, never on "the algorithm".
And every applicant can appeal within 14 days to a different reviewer.`);

// ================================================================= 14. applicant journey
s = slide("Part C · One applicant's journey", "From application to appeal: where people step in", { kc: K.orangeD });
{
  const J = pngSize("diagrams/applicant_journey.png"), w = 10.2, h = w * J.h / J.w, x = (W - w) / 2;
  box(s, x - 0.12, 1.6 - 0.12, w + 0.24, h + 0.24, { fill: K.bg, line: K.line, shadow: true, name: "!!journey card" });
  s.addImage({ path: R("diagrams/applicant_journey.png"), x, y: 1.6, w, h, objectName: "!!journey", altText: "Applicant journey in three swimlanes" });
}
s.addNotes(`[USMAN, about 45 s]
Here is the same design from one applicant's point of view, in three lanes: the applicant, the AI system and the committee.
The applicant gives consent, the AI checks the data and scores it, and then the important fork: flagged cases get a full review, clear cases a batch sign-off, but in both lanes a person signs the final decision.
The applicant gets a letter with reasons and can appeal; a different member re-reviews. The green tags show which principle each step serves, and the audit log runs under everything.`);

// ================================================================= 15. risk heat map
s = slide("Ethical risk assessment", "Eight risks, each with a mitigation and an owner", { kc: K.orangeD });
const RISKS = [
  ["Model copies historical bias", "H", "H", "Ethics board"],
  ["Proxy fields reintroduce bias", "H", "M", "Data science team"],
  ["Reviewers rubber-stamp scores", "M", "H", "Admissions director"],
  ["Sensitive data leaks", "M", "H", "Data-protection officer"],
  ["Missing records disadvantage people", "M", "M", "Admissions committee"],
  ["Hard cut-offs widen gaps (11 → 14 pp)", "M", "M", "Academic council"],
  ["Rejections can't be contested", "M", "H", "Admissions committee"],
  ["Drift or gaming over time", "M", "M", "Data science team"],
];
const LV = { L: 0, M: 1, H: 2 }, GX = 1.55, GY = 1.9, CS = 1.45;
const heat = [["E7F6F1", "E7F6F1", "FFF4D6"], ["E7F6F1", "FFF4D6", "FDE3D3"], ["FFF4D6", "FDE3D3", "FBC9AE"]]; // [likelihood][impact]
for (let l = 0; l < 3; l++) for (let im = 0; im < 3; im++) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: GX + im * CS, y: GY + (2 - l) * CS, w: CS - 0.08, h: CS - 0.08, rectRadius: 0.08, fill: { color: heat[l][im] }, line: { color: "FFFFFF", width: 0 } });
}
["Low", "Medium", "High"].forEach((t, i) => {
  T(s, t, { x: GX + i * CS, y: GY + 3 * CS + 0.02, w: CS - 0.08, h: 0.3, fontSize: 12, color: K.ink2, align: "center" });
  T(s, t, { x: GX - 0.95, y: GY + (2 - i) * CS, w: 0.85, h: CS - 0.08, fontSize: 12, color: K.ink2, align: "right", valign: "middle" });
});
T(s, "Impact →", { x: GX, y: GY + 3 * CS + 0.32, w: 3 * CS, h: 0.3, fontSize: 12, bold: true, color: K.ink2, align: "center" });
T(s, "Likelihood →", { x: M - 0.45, y: GY + CS, w: 0.3, h: CS, fontSize: 12, bold: true, color: K.ink2, align: "center", valign: "middle", vert: "vert270" });
const cellCount = {};
RISKS.forEach(([, l, im], i) => {
  const key = l + im, k = (cellCount[key] = (cellCount[key] || 0) + 1) - 1;
  const cx = GX + LV[im] * CS + 0.2 + (k % 3) * 0.4, cy = GY + (2 - LV[l]) * CS + 0.25 + Math.floor(k / 3) * 0.45;
  s.addShape(pres.shapes.OVAL, { x: cx, y: cy, w: 0.36, h: 0.36, fill: { color: K.ink }, line: { color: "FFFFFF", width: 1.5 } });
  T(s, String(i + 1), { x: cx, y: cy, w: 0.36, h: 0.36, fontSize: 12, bold: true, color: "FFFFFF", align: "center", valign: "middle" });
});
RISKS.forEach(([r, , , own], i) => {
  const y = 1.8 + i * 0.6;
  T(s, String(i + 1), { x: 6.55, y, w: 0.4, h: 0.5, fontFace: HEAD, fontSize: 15, color: K.orange, valign: "middle" });
  T(s, r, { x: 6.95, y, w: 3.65, h: 0.5, fontSize: 14, valign: "middle" });
  T(s, own, { x: 10.6, y, w: 2.15, h: 0.5, fontSize: 13, color: K.ink2, valign: "middle" });
});
T(s, "Owner", { x: 10.6, y: 1.45, w: 2, h: 0.3, fontSize: 12, bold: true, color: K.ink3 });
s.addNotes(`[USMAN, about 1 min]
The risk assessment. On the left, each risk is placed by likelihood and impact; on the right, every risk has an owner, a real role in the university, not "the system". The full mitigations are in Table 4 of the report.
The top-right risk is risk 1: the model copying historical bias, which is both likely and severe. It is mitigated by excluding sensitive fields, the GA fairness penalty, reweighing, and the four-fifths alert that blocks a model release.
Risk 6 is one we found ourselves: the hard eligibility cut-off raised the gap among qualified applicants from 11 to 14 points. We keep it because the minimums are university policy, but near-threshold cases go to humans and the academic council reviews the cut-offs every year.`);

// ================================================================= 16. defending ethics vs accuracy
s = slide("Defending our choices", "Why we accept a small loss of accuracy", { kc: K.orangeD, tw: 9 });
meter(s, 8.9);
const DEF = [
  ["−2.2 / +3.8", "The lost accuracy was accuracy at repeating bias", "Agreement with the past fell 2.2 pp; accuracy against true qualification rose 3.8 pp. The changed decisions went mostly to qualified low-income and rural applicants."],
  ["Not for trade", "Some choices are not up for negotiation", "Ranking by gender, income or region is direct discrimination and special-category data. A more accurate but unlawful model is not an option."],
  ["λ = 1", "We stopped before fairness did harm", "Beyond λ ≈ 0.25 the gains were noise. A forced zero gap needs group-specific cut-offs: another kind of unequal treatment."],
  ["0.72 < 0.80", "We report our own shortfalls", "Our hybrid still fails the four-fifths rule for rural applicants, so our own alert fires: no launch without ethics-board review. The eligibility gate also widened one gap (11 → 14 pp)."],
];
DEF.forEach(([big, h, b], i) => {
  const x = M + (i % 2) * 6.15, y = 1.8 + Math.floor(i / 2) * 2.5;
  box(s, x, y, 5.95, 2.3, { fill: K.bg, line: K.line, shadow: true, name: `!!def ${i}` });
  T(s, big, { x: x + 0.3, y: y + 0.2, w: 5.4, h: 0.6, fontFace: HEAD, fontSize: 26, color: i === 0 ? K.blue : K.orange });
  T(s, h, { x: x + 0.3, y: y + 0.82, w: 5.4, h: 0.4, fontFace: HEAD, fontSize: 16 });
  T(s, b, { x: x + 0.3, y: y + 1.25, w: 5.4, h: 1.0, fontSize: 13, color: K.ink2 });
});
s.addNotes(`[USMAN, about 1.5 min]
Finally, the question every marker will ask: you gave up accuracy, can you defend that? Four answers.
One: the accuracy we lost was accuracy at repeating the past. Agreement with old decisions fell 2.2 points, but accuracy at finding truly qualified students rose 3.8 points. The decisions that changed were mostly qualified poor and rural applicants the biased model rejected.
Two: some choices are not trade-offs at all. Using gender or income to rank people is discrimination, and the law treats that data as special. No accuracy gain justifies it.
Three: we did not push fairness at any price. Beyond a small fairness weight the gains were noise, and forcing a zero gap would need different cut-offs per group, which is unequal treatment of another kind. The rest is better handled by human review, need-based scholarships and outreach.
Four: we are honest about our own shortfalls. Our hybrid's worst group ratio is 0.72 for rural applicants, income 0.79, gender 0.88, so it does not yet pass the four-fifths rule, and no fairness weight we tried does. Our own alert would fire, so it cannot launch without ethics-board review, and every rural or low-income case near the cut-off goes to a person. Our eligibility gate also made one gap worse, from 11 to 14 points; we kept it because the minimums are public policy, and put it on the risk register.`);

// ================================================================= 17. conclusion + questions
s = slide("Conclusion", "AI recommends. Safeguards check. People decide.");
[["1", "No single approach is enough", "Accurate models copied bias; readable rules were too crude."],
 ["2", "A hybrid takes the best of three", "Rules for policy, a GA for fair field choice, an ensemble for ranking."],
 ["3", "Gap 21.8 → 8.9 pp", "Ratio 0.45 → 0.72 (not yet 0.80). Cost: 2.2 pp agreement; +3.8 pp real accuracy."],
 ["4", "Humans own every decision", "Review, sign-off, logged overrides and appeals."]].forEach(([n, h, b], i) => {
  const y = 1.8 + i * 1.15;
  T(s, n, { x: M, y, w: 0.6, h: 0.6, fontFace: HEAD, fontSize: 28, color: K.blue });
  T(s, h, { x: M + 0.7, y, w: 6.4, h: 0.42, fontFace: HEAD, fontSize: 18 });
  T(s, b, { x: M + 0.7, y: y + 0.45, w: 6.4, h: 0.55, fontSize: 14, color: K.ink2 });
});
[[K.blue, K.blueL, "AI models"], [K.green, K.greenL, "Safeguards"], [K.orange, K.orangeL, "People decide"]].forEach(([c, l, t], i) => {
  box(s, 8.3 + i * 1.5, 2.0, 1.44, 0.95, { fill: l, line: c, lw: 1.5, r: 0.16, name: `!!legend ${i}` });
  T(s, t, { x: 8.3 + i * 1.5, y: 2.0, w: 1.44, h: 0.95, fontFace: HEAD, fontSize: 13, color: c, align: "center", valign: "middle", objectName: `!!legend ${i} text` });
});
T(s, "Questions?", { x: 8.4, y: 3.55, w: 4.3, h: 0.9, fontFace: HEAD, fontSize: 40, color: K.ink, align: "center" });
T(s, [
  { text: "Syed Muhammad Ali Jawwad", options: { bold: true } }, { text: "  510557", options: { color: K.blue, breakLine: true } },
  { text: "Muhammad Aashir Aslam", options: { bold: true } }, { text: "  506616", options: { color: K.blue, breakLine: true } },
  { text: "Ameer Usman", options: { bold: true } }, { text: "  509042", options: { color: K.blue } },
], { x: 8.4, y: 4.7, w: 4.3, h: 1.2, fontSize: 15, align: "center", paraSpaceAfter: 4, objectName: "!!names" });
s.addNotes(`[USMAN, about 30 s]
To conclude: no single approach is enough; accurate models copied bias and readable rules were too crude. Our hybrid takes the best of three, cuts the largest gap from 21.8 to 8.9 points, and is more accurate on the truth. It is not yet at the four-fifths line, and we say so. And every decision is made, signed and answerable by a person.
AI recommends, safeguards check, people decide. Thank you; we are happy to take questions. Backup slides follow for the trade-off sweep, scholarships and robustness, and a worked explanation.`);

// ================================================================= backup slides
s = slide("Backup · Trade-off sweep", "How the fairness weight λ changes the result");
s.addTable([
  ["λ", "Agree with past", "Accuracy vs truth", "Largest gap", "4/5 ratio", "Fields"].map((t) => ({ text: t, options: { bold: true, color: "FFFFFF", fill: { color: K.blueD } } })),
  ...[["0", "89.8%", "87.8%", "14.1 pp", "0.59", "7"], ["0.25", "88.3%", "89.9%", "9.1 pp", "0.74", "6"], ["0.5", "88.2%", "90.6%", "10.9 pp", "0.68", "8"],
    ["1  (chosen)", "88.0%", "90.2%", "8.9 pp", "0.72", "4"], ["2", "88.1%", "90.5%", "7.7 pp", "0.76", "6"], ["4", "88.1%", "90.5%", "7.7 pp", "0.76", "6"]]
    .map((r, i) => r.map((t) => ({ text: t, options: { bold: i === 3, fill: { color: i === 3 ? K.blueL : (i % 2 ? K.panel : K.bg) } } }))),
], { x: M, y: 1.8, w: 7.6, colW: [1.5, 1.35, 1.45, 1.25, 1.1, 0.95], fontFace: BODY, fontSize: 14, color: K.ink, rowH: 0.55, valign: "middle", align: "center", border: { type: "solid", pt: 0.5, color: K.line } });
T(s, bullets(["Any λ ≥ 0.25 removes most of the gap", "The effect is not steady (0.5 is worse than 0.25): one GA run per λ, so small differences are noise", "λ = 1 keeps only 4 fields: the simplest model to explain", "No λ reaches the 0.80 line (best 0.76)", "The ethics board records λ and reviews it yearly"]),
  { x: 8.6, y: 1.8, w: 4.2, h: 4.5, fontSize: 15, color: K.ink2, paraSpaceAfter: 10 });
s.addNotes("Backup. If asked why λ = 1 and not 2: λ = 2 gave 7.7 pp, but the sweep is not monotonic and each point is one GA run, so we chose the simplest model among the good ones. λ = 2 also has a slightly better four-fifths ratio, 0.76 against 0.72, but neither passes 0.80, so the choice does not change the conclusion. In a real deployment we would repeat with several seeds.");

s = slide("Backup · Scholarships and robustness", "Rare classes and messy data");
s.addTable([
  ["Scholarship model (8% positive)", "PR-AUC", "F1", "Recall"].map((t) => ({ text: t, options: { bold: true, color: "FFFFFF", fill: { color: K.blueD } } })),
  ...[["Symbolic rules", ".712", ".627", ".703"], ["Neural network", ".726", ".600", ".730"], ["Genetic algorithm", ".818", ".699", ".770"],
    ["Ensemble, class-weighted", ".837", ".720", ".730"], ["Ensemble, no balancing", ".841", ".715", ".662"]]
    .map((r, i) => r.map((t, j) => ({ text: t, options: { align: j ? "center" : "left", bold: i === 3, fill: { color: i === 3 ? K.blueL : (i % 2 ? K.panel : K.bg) } } }))),
], { x: M, y: 1.8, w: 6.0, colW: [2.85, 1.05, 1.05, 1.05], fontFace: BODY, fontSize: 14, color: K.ink, rowH: 0.5, valign: "middle", border: { type: "solid", pt: 0.5, color: K.line } });
s.addTable([
  ["Accuracy drop", "+40% missing", "Noise 1 SD"].map((t) => ({ text: t, options: { bold: true, color: "FFFFFF", fill: { color: K.blueD } } })),
  ...[["Ensemble", "−5.6", "−7.2"], ["Genetic algorithm", "−4.7", "−9.6"], ["Our hybrid", "−7.1", "−7.6"], ["Neural network", "−6.1", "−6.0"], ["Symbolic rules", "−8.4", "−9.5"]]
    .map((r, i) => r.map((t, j) => ({ text: t, options: { align: j ? "center" : "left", bold: i === 2, fill: { color: i === 2 ? K.blueL : (i % 2 ? K.panel : K.bg) } } }))),
], { x: 6.95, y: 1.8, w: 5.8, colW: [2.4, 1.7, 1.7], fontFace: BODY, fontSize: 14, color: K.ink, rowH: 0.5, valign: "middle", border: { type: "solid", pt: 0.5, color: K.line } });
T(s, "Class weighting raises recall from 66% to 73%: fewer deserving students missed. Our hybrid is less robust to missing data than the full ensemble because it uses fewer fields, so missing key data always triggers human review.",
  { x: M, y: 5.2, w: 12.1, h: 1.0, fontSize: 15, color: K.ink2 });
s.addNotes("Backup. PR-AUC is used instead of accuracy because with 8% positives a model that says 'no' to everyone is 92% accurate. Drops are in percentage points of agreement with past decisions.");

s = slide("Backup · One explanation", "What a reviewer sees for one applicant");
box(s, M, 1.8, 5.6, 4.85, { fill: K.bg, shadow: true });
T(s, [{ text: "One test applicant:  ", options: { bold: true } }, { text: "low-income, truly qualified", options: { color: K.ink2 } }], { x: M + 0.3, y: 2.0, w: 5, h: 0.4, fontSize: 15 });
T(s, "0.55", { x: M + 0.3, y: 2.5, w: 2, h: 0.9, fontFace: HEAD, fontSize: 44, color: K.blue });
T(s, "score, cut-off 0.56\n→ Not recommended, but close:\n   sent to human review", { x: M + 2.2, y: 2.55, w: 3.2, h: 1.0, fontSize: 14, color: K.ink2 });
T(s, [{ text: "What would change it:  ", options: { bold: true, color: K.greenD } }, { text: "2 more entry-test points" }], { x: M + 0.3, y: 3.8, w: 5, h: 0.4, fontSize: 15 });
T(s, "Matric 80.8%  ·  HSSC 77.6%  ·  Entry test 56.9  ·  Reference 6 / 10", { x: M + 0.3, y: 4.4, w: 5.1, h: 0.7, fontSize: 13, color: K.ink2 });
T(s, "Main reasons (effect on score vs a typical applicant)", { x: 6.7, y: 1.8, w: 6, h: 0.4, fontFace: HEAD, fontSize: 16 });
[["Matric 80.8 (typical 73.8)", 0.381], ["HSSC 77.6 (typical 70.7)", 0.249], ["Reference 6 (typical 7)", -0.102], ["Entry test 56.9 (typical 56.1)", -0.032]].forEach(([l, v], i) => {
  const y = 2.4 + i * 0.75, zero = 10.0, scale = 5.0, col = v > 0 ? K.green : K.orange;
  T(s, l, { x: 6.7, y, w: 3.2, h: 0.5, fontSize: 13, valign: "middle" });
  s.addShape(pres.shapes.RECTANGLE, { x: v > 0 ? zero : zero + v * scale, y: y + 0.1, w: Math.abs(v) * scale, h: 0.3, fill: { color: col }, line: { color: col, width: 0 } });
  T(s, (v > 0 ? "+" : "") + v.toFixed(2), { x: v > 0 ? zero + v * scale + 0.08 : zero + 0.08, y, w: 0.8, h: 0.5, fontSize: 13, bold: true, valign: "middle" });
});
s.addShape(pres.shapes.LINE, { x: 10.0, y: 2.3, w: 0, h: 3.1, line: { color: K.ink3, width: 1 } });
T(s, "Method: permutation importance for the global view; for one applicant, each field is set to the typical (median) value and the score change is measured.", { x: 6.7, y: 5.6, w: 6.0, h: 0.9, fontSize: 12, color: K.ink3 });
s.addNotes("Backup. This is a real applicant from our test set. Their score is 0.55 against a cut-off of 0.56, so the model alone would not recommend them; because they are within 0.05 of the cut-off they go to a human. The letter would state the main reasons and that 2 more entry-test points would change the recommendation.");

// ---------------------------------------------------------------- write, then add Morph to every slide
const MORPH = '<mc:AlternateContent xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006">' +
  '<mc:Choice xmlns:p159="http://schemas.microsoft.com/office/powerpoint/2015/09/main" Requires="p159">' +
  '<p:transition spd="slow" xmlns:p14="http://schemas.microsoft.com/office/powerpoint/2010/main" p14:dur="1250"><p159:morph option="byObject"/></p:transition>' +
  '</mc:Choice><mc:Fallback><p:transition spd="slow"><p:fade/></p:transition></mc:Fallback></mc:AlternateContent>';
(async () => {
  await pres.writeFile({ fileName: OUT });
  const zip = await JSZip.loadAsync(fs.readFileSync(OUT));
  const slides = Object.keys(zip.files).filter((f) => /^ppt\/slides\/slide\d+\.xml$/.test(f));
  for (const f of slides) {
    let xml = await zip.file(f).async("string");
    if (xml.includes("<p:transition")) continue;
    xml = xml.includes("</p:clrMapOvr>") ? xml.replace("</p:clrMapOvr>", "</p:clrMapOvr>" + MORPH) : xml.replace("</p:sld>", MORPH + "</p:sld>");
    zip.file(f, xml);
  }
  const clean = new JSZip();
  for (const [name, entry] of Object.entries(zip.files)) if (!entry.dir) clean.file(name, await entry.async("nodebuffer"), { createFolders: false });
  fs.writeFileSync(OUT, await clean.generateAsync({ type: "nodebuffer", compression: "DEFLATE" }));
  console.log(`wrote ${OUT} (${slides.length} slides, Morph on each)`);
})();
