// Builds the CEP report (version 2) as a Word document: title page, contents, report, appendix.
//   .venv\\Scripts\\python report\\collect_numbers.py     (collect the results first)
//   node report/build_report.js
// Output: report/CS370_CEP_Report_v2.docx. Open it in Word and update the contents page (report/finish.ps1 does both).
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, Header, Footer, AlignmentType,
  WidthType, BorderStyle, PageNumber, HeadingLevel, LevelFormat, VerticalAlign, TableLayoutType, ShadingType,
  TableOfContents, SectionType, PageOrientation,
} = require("docx");

const C = require(path.join(__dirname, "content.js"));
const { N, T } = JSON.parse(fs.readFileSync(path.join(__dirname, "numbers.json"), "utf8"));
const ROOT = path.resolve(__dirname, "..");
const FONT = "Times New Roman";
const ACCENT = "1F4E79";          // dark blue for headings and table headers
const RULE = "BFC7D1";
const PAGE_W = 11906, PAGE_H = 16838, MARGIN = 1273;   // A4
const TEXT_W = PAGE_W - 2 * MARGIN;                    // 9360 DXA
const BODY = 23;                                       // 11.5 pt

// ---------------------------------------------------------------- numbers and cross-references
// First pass over the text: number sections, tables and figures in order, and references by first use.
const label = { sec: {}, tab: {}, fig: {} }, refOrder = [];
{
  let a = 0, b = 0, t = 0, f = 0;
  for (const x of C.body) {
    if (x.h1 && !x.unnumbered) { a += 1; b = 0; if (x.key) label.sec[x.key] = `${a}`; }
    if (x.h2) { b += 1; if (x.key) label.sec[x.key] = `${a}.${b}`; }
    if (x.table) { t += 1; label.tab[x.table.key] = `Table ${t}`; }
    if (x.fig) { f += 1; label.fig[x.fig.key] = `Figure ${f}`; }
  }
  for (const m of JSON.stringify([C.abstract, C.body]).matchAll(/\[@(\w+)\]/g)) if (!refOrder.includes(m[1])) refOrder.push(m[1]);
  const unused = Object.keys(C.refs).filter(k => !refOrder.includes(k)), missing = refOrder.filter(k => !C.refs[k]);
  if (unused.length || missing.length) throw new Error(`references unused: ${unused} missing: ${missing}`);
}
function fill(t) {
  for (let i = 0; i < 2; i++) t = t.replace(/\{\{(\w+)\}\}/g, (_, k) => { if (!(k in N)) throw new Error("no number " + k); return N[k]; });
  return t.replace(/\{(sec|tab|fig):(\w+)\}/g, (_, g, k) => { if (!label[g][k]) throw new Error(`no ${g}:${k}`); return label[g][k]; })
    .replace(/\[@(\w+)\]/g, (_, k) => `[${refOrder.indexOf(k) + 1}]`);
}

// ---------------------------------------------------------------- inline markup: **bold**, *italic*
function runs(text, base = {}) {
  text = fill(String(text)).replace(/(^|[\s(\[*])"/g, "$1\u201C").replace(/"/g, "\u201D").replace(/'/g, "\u2019");
  const out = [];
  const re = /(\*\*[^*]+\*\*|(?<![\w*])\*(?=\S)[^*]+?(?<=\S)\*(?!\w))/g;
  let last = 0, m;
  const mk = (t, extra = {}) => new TextRun({ text: t, font: FONT, size: BODY, ...base, ...extra });
  while ((m = re.exec(text))) {
    if (m.index > last) out.push(mk(text.slice(last, m.index)));
    const t = m[0];
    out.push(t.startsWith("**") ? mk(t.slice(2, -2), { bold: true }) : mk(t.slice(1, -1), { italics: true }));
    last = m.index + t.length;
  }
  if (last < text.length) out.push(mk(text.slice(last)));
  return out;
}

const para = (text, opt = {}) => new Paragraph({
  children: runs(text, opt.run || {}),
  alignment: AlignmentType.JUSTIFIED,
  spacing: { before: 0, after: opt.after ?? 120, line: 264 },
  keepNext: !!opt.keepNext,
});

let tableNo = 0, figNo = 0;
function table(t) {
  tableNo += 1;
  const sz = t.size || 19;
  const body = typeof t.rows === "string" ? T[t.rows].map(x => t.suffixLast ? [...x.slice(0, -1), x[x.length - 1] + t.suffixLast] : x) : t.rows;
  if (body.some(x => x.length !== t.head.length)) throw new Error("columns differ in table " + t.key);
  const total = t.cols.reduce((a, b) => a + b, 0);
  const cols = t.cols.map(c => Math.round(c / total * TEXT_W));
  cols[cols.length - 1] += TEXT_W - cols.reduce((a, b) => a + b, 0);
  const line = { style: BorderStyle.SINGLE, size: 4, color: RULE };
  const none = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
  const align = (i) => (t.align && t.align[i] === "c") ? AlignmentType.CENTER : AlignmentType.LEFT;
  const mk = (cells, r, isHead) => new TableRow({
    cantSplit: true,
    tableHeader: isHead,
    children: cells.map((txt, i) => new TableCell({
      width: { size: cols[i], type: WidthType.DXA },
      margins: { top: 50, bottom: 50, left: 80, right: 80 },
      verticalAlign: VerticalAlign.CENTER,
      shading: isHead ? { type: ShadingType.CLEAR, color: "auto", fill: ACCENT }
        : (t.highlight && t.highlight.includes(r)) ? { type: ShadingType.CLEAR, color: "auto", fill: "E3EEF9" }
        : (r % 2 ? { type: ShadingType.CLEAR, color: "auto", fill: "F5F7FA" } : undefined),
      borders: { top: none, left: none, right: none, bottom: line },
      children: String(txt).split("\n").map(lineTxt => new Paragraph({
        alignment: align(i), spacing: { before: 0, after: 0, line: 240 },
        keepNext: t.split ? r < 1 : (r < body.length - 1 || !!t.note),
        children: runs(lineTxt, isHead ? { size: sz, bold: true, color: "FFFFFF" }
          : { size: sz, bold: i === 0 && t.boldFirst }),
      })),
    })),
  });
  const caption = new Paragraph({ keepNext: true, spacing: { before: 160, after: 60 },
    children: [new TextRun({ text: `Table ${tableNo}. `, font: FONT, size: 21, bold: true, color: ACCENT }),
      ...runs(t.caption, { size: 21, color: ACCENT })] });
  const tbl = new Table({
    width: { size: TEXT_W, type: WidthType.DXA }, columnWidths: cols, layout: TableLayoutType.FIXED,
    rows: [mk(t.head, -1, true), ...body.map((r, i) => mk(r, i, false))],
  });
  const after = t.note
    ? new Paragraph({ spacing: { before: 50, after: 160 }, keepLines: true, children: runs(t.note, { size: 18, italics: true, color: "444444" }) })
    : new Paragraph({ spacing: { before: 0, after: 80, line: 120, lineRule: "exact" }, children: [] });
  return [caption, tbl, after];
}

function figure(f) {
  figNo += 1;
  const buf = fs.readFileSync(path.join(ROOT, f.file));
  const w = buf.readUInt32BE(16), h = buf.readUInt32BE(20);   // PNG header
  const width = f.width;                                      // px at 96 dpi; text width = 624 px, 950 on a landscape page
  return [
    new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 140, after: 60 },
      children: [new ImageRun({ type: "png", data: buf, transformation: { width, height: Math.round(width * h / w) },
        altText: { name: f.key, title: f.key, description: fill(f.caption) } })] }),
    new Paragraph({ alignment: AlignmentType.LEFT, spacing: { before: 0, after: 180 },
      children: [new TextRun({ text: `Figure ${figNo}. `, font: FONT, size: 21, bold: true, color: ACCENT }),
        ...runs(f.caption, { size: 20, color: "333333" })] }),
  ];
}

const h1 = (n, text) => new Paragraph({
  heading: HeadingLevel.HEADING_1, keepNext: true, spacing: { before: 260, after: 100 },
  children: [new TextRun({ text: n ? `${n}.  ${text}` : text, font: FONT, size: 30, bold: true, color: ACCENT })],
});
const h2 = (n, text) => new Paragraph({
  heading: HeadingLevel.HEADING_2, keepNext: true, spacing: { before: 160, after: 60 },
  children: [new TextRun({ text: `${n}  ${text}`, font: FONT, size: 25, bold: true, color: "222222" })],
});
const item = (text, reference, instance = 0, last = false) => new Paragraph({
  numbering: { reference, level: 0, instance }, alignment: AlignmentType.JUSTIFIED, keepLines: true,
  spacing: { before: 0, after: last ? 120 : 50, line: 264 }, children: runs(text),
});
const equation = (key) => new Paragraph({
  alignment: AlignmentType.CENTER, spacing: { before: 60, after: 150, line: 276 }, keepLines: true,
  children: runs(C.equations[key], { font: "Cambria Math", size: 21 }),
});

let n1 = 0, n2 = 0, lists = 0;
function render(blocks) {
  const out = [];
  for (const b of blocks) {
    if (b.h1) { n1 += 1; n2 = 0; out.push(h1(b.unnumbered ? "" : n1, b.h1)); }
    else if (b.h2) { n2 += 1; out.push(h2(`${n1}.${n2}`, b.h2)); }
    else if (b.p) out.push(para(b.p, b));
    else if (b.bullets) b.bullets.forEach((x, i) => out.push(item(x, "dots", 0, i === b.bullets.length - 1)));
    else if (b.numbers) { lists += 1; b.numbers.forEach((x, i) => out.push(item(x, "nums", lists, i === b.numbers.length - 1))); }
    else if (b.eq) out.push(equation(b.eq));
    else if (b.table) out.push(...table(b.table));
    else if (b.fig) out.push(...figure(b.fig));
    else if (b.refs) refOrder.map(k => C.refs[k]).forEach((r, i) => out.push(new Paragraph({
      spacing: { before: 0, after: 25, line: 240 }, indent: { left: 440, hanging: 440 },
      tabStops: [{ type: "left", position: 440 }], keepLines: true, children: runs(`[${i + 1}]\t${r}`, { size: 20 }),
    })));
  }
  return out;
}

// ---------------------------------------------------------------- title page (same layout as the team's own title page)
const line = (text, size, opt = {}) => new Paragraph({
  alignment: AlignmentType.CENTER, spacing: { before: opt.before || 0, after: opt.after || 0, line: 240 }, indent: opt.indent, border: opt.border,
  children: [new TextRun({ text, font: FONT, size, color: "111111", bold: !!opt.bold, allCaps: !!opt.caps, characterSpacing: opt.caps ? 30 : 0 })],
});
const rule = (size) => ({ style: BorderStyle.SINGLE, size, color: "111111" }), noRule = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
const coverTable = (rows, widths, look) => new Table({
  width: { size: 7200, type: WidthType.DXA }, columnWidths: widths, layout: TableLayoutType.FIXED, alignment: AlignmentType.CENTER,
  borders: { top: noRule, bottom: noRule, left: noRule, right: noRule, insideHorizontal: noRule, insideVertical: noRule },
  rows: rows.map((r, i) => new TableRow({ children: r.map((t, j) => new TableCell({
    width: { size: widths[j], type: WidthType.DXA }, borders: { top: noRule, left: noRule, right: noRule, bottom: look(i).line ? rule(look(i).line) : noRule },
    children: [new Paragraph({ alignment: j ? AlignmentType.RIGHT : AlignmentType.LEFT, spacing: { before: 90, after: 90, line: 240 },
      children: [new TextRun({ text: t, font: FONT, size: 24, color: "111111", bold: look(i).bold || (look(i).boldLeft && j === 0) })] })],
  })) })),
});
const logo = (file, w, h, name) => new ImageRun({ type: "png", data: fs.readFileSync(path.join(__dirname, "img", file)), transformation: { width: w, height: h }, altText: { name, title: name, description: name } });
const last = C.authors.length;
const cover = [
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 0, after: 280, line: 240 }, children: [
    logo("nust.png", 120, 120, "NUST logo"), new TextRun({ text: "            ", font: FONT, size: 24 }), logo("mcs.png", 150, 120, "Military College of Signals logo")] }),
  line("National University of Sciences and Technology", 30, { bold: true, after: 60 }),
  line("Military College of Signals", 26, { after: 200, border: { bottom: { style: BorderStyle.SINGLE, size: 8, space: 1, color: "111111" } } }),
  line("Complex Engineering Problem", 24, { caps: true, before: 720, after: 240 }),
  line(C.title, 44, { bold: true, after: 240, indent: { left: 360, right: 360 } }),
  line("Artificial Intelligence (CS-370)", 26, { after: 1400 }),
  coverTable([["Submitted by", "CMS ID"], ...C.authors], [5000, 2200], i => ({ line: i === 0 || i === last ? 8 : 2, bold: i === 0 })),
  new Paragraph({ spacing: { before: 1300, after: 0, line: 240 }, children: [] }),
  coverTable([["Submitted to", "Ma\u2019am Rabia"], ["Class", "SE-30 (B)"], ["Submission date", C.date]], [3600, 3600], () => ({ boldLeft: true })),
];

// ---------------------------------------------------------------- abstract and contents
const front = [
  new Paragraph({ spacing: { before: 0, after: 100 }, children: [new TextRun({ text: "Abstract", font: FONT, size: 30, bold: true, color: ACCENT })] }),
  para(C.abstract),
  new Paragraph({ spacing: { before: 60, after: 300 }, children: [new TextRun({ text: "Keywords: ", font: FONT, size: BODY, bold: true }), ...runs(C.keywords, { italics: true })] }),
  new Paragraph({ spacing: { before: 0, after: 100 }, children: [new TextRun({ text: "Contents", font: FONT, size: 30, bold: true, color: ACCENT })] }),
  new TableOfContents("Contents", { hyperlink: true, headingStyleRange: "1-2" }),
];
const footer = new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [
  new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 20, color: "555555" })] })] });

const PAGE = { size: { width: PAGE_W, height: PAGE_H }, margin: { top: 1200, bottom: 1200, left: MARGIN, right: MARGIN, header: 560, footer: 600 } };
// Wide figures get their own landscape page; everything else stays portrait.
function bodySections() {
  const parts = [];
  for (const x of C.body) {
    const wide = !!(x.fig && x.fig.landscape);
    if (!parts.length || parts[parts.length - 1].wide !== wide) parts.push({ wide, blocks: [] });
    parts[parts.length - 1].blocks.push(x);
  }
  return parts.map(p => ({
    properties: { type: SectionType.NEXT_PAGE, page: p.wide ? { ...PAGE, size: { ...PAGE.size, orientation: PageOrientation.LANDSCAPE }, margin: { ...PAGE.margin, top: 1000, bottom: 1000 } } : PAGE },
    footers: { default: footer }, children: render(p.blocks) }));
}
const doc = new Document({
  creator: C.authors.map(a => a[0]).join(", "),
  title: C.title,
  styles: {
    default: { document: { run: { font: FONT, size: BODY } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 30, bold: true, color: ACCENT }, paragraph: { keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 25, bold: true }, paragraph: { keepNext: true, outlineLevel: 1 } },
      { id: "TOC1", name: "toc 1", basedOn: "Normal", next: "Normal", run: { font: FONT, size: 21, bold: true },
        paragraph: { spacing: { before: 40, after: 0 }, tabStops: [{ type: "right", position: TEXT_W, leader: "dot" }] } },
      { id: "TOC2", name: "toc 2", basedOn: "Normal", next: "Normal", run: { font: FONT, size: 20 },
        paragraph: { spacing: { before: 0, after: 0 }, indent: { left: 280 }, tabStops: [{ type: "right", position: TEXT_W, leader: "dot" }] } },
    ],
  },
  numbering: { config: [{ reference: "dots", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•",
    alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 400, hanging: 260 } } } }] },
    { reference: "nums", levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.",
      alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 440, hanging: 360 } } } }] }] },
  sections: [
    { properties: { page: PAGE }, children: cover },
    { properties: { type: SectionType.NEXT_PAGE, page: { ...PAGE, pageNumbers: { start: 1 } } }, footers: { default: footer }, children: front },
    ...bodySections(),
  ],
});

const out = path.join(__dirname, "CS370_CEP_Report_v2.docx");
Packer.toBuffer(doc).then(b => { fs.writeFileSync(out, b); console.log("wrote", out, `(${tableNo} tables, ${figNo} figures)`); });
