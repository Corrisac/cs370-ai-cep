// Builds the CEP report as a simple single-column Word document.
//   node report/build_report.js            (run from the repository root)
// Output: report/CS370_CEP_Report.docx
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, Header, Footer, AlignmentType,
  WidthType, BorderStyle, PageNumber, HeadingLevel, LevelFormat, VerticalAlign, TableLayoutType, ShadingType,
} = require("docx");

const C = require(path.join(__dirname, "content.js"));
const ROOT = path.resolve(__dirname, "..");
const FONT = "Calibri";
const ACCENT = "1F4E79";          // dark blue for headings and table headers
const RULE = "BFC7D1";
const PAGE_W = 11906, PAGE_H = 16838, MARGIN = 1134;   // A4, 2 cm margins
const TEXT_W = PAGE_W - 2 * MARGIN;                    // 9638 DXA
const BODY = 21;                                       // 10.5 pt

// ---------------------------------------------------------------- inline markup: **bold**, *italic*
function runs(text, base = {}) {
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
  spacing: { before: 0, after: opt.after ?? 100, line: 252 },
  keepNext: !!opt.keepNext,
});

let tableNo = 0, figNo = 0;
function table(t) {
  tableNo += 1;
  const sz = t.size || 17;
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
      margins: { top: 45, bottom: 45, left: 80, right: 80 },
      verticalAlign: VerticalAlign.CENTER,
      shading: isHead ? { type: ShadingType.CLEAR, color: "auto", fill: ACCENT }
        : (t.highlight && t.highlight.includes(r)) ? { type: ShadingType.CLEAR, color: "auto", fill: "E3EEF9" }
        : (r % 2 ? { type: ShadingType.CLEAR, color: "auto", fill: "F5F7FA" } : undefined),
      borders: { top: none, left: none, right: none, bottom: line },
      children: String(txt).split("\n").map(lineTxt => new Paragraph({
        alignment: align(i), spacing: { before: 0, after: 0, line: 240 },
        keepNext: t.split ? r < 1 : r < t.rows.length - 1,
        children: runs(lineTxt, isHead ? { size: sz, bold: true, color: "FFFFFF" }
          : { size: sz, bold: i === 0 && t.boldFirst }),
      })),
    })),
  });
  const caption = new Paragraph({ keepNext: true, spacing: { before: 160, after: 60 },
    children: [new TextRun({ text: `Table ${tableNo}. `, font: FONT, size: 19, bold: true, color: ACCENT }),
      ...runs(t.caption, { size: 19, color: ACCENT })] });
  const tbl = new Table({
    width: { size: TEXT_W, type: WidthType.DXA }, columnWidths: cols, layout: TableLayoutType.FIXED,
    rows: [mk(t.head, -1, true), ...t.rows.map((r, i) => mk(r, i, false))],
  });
  const after = t.note
    ? new Paragraph({ spacing: { before: 50, after: 160 }, children: runs(t.note, { size: 17, italics: true, color: "555555" }) })
    : new Paragraph({ spacing: { before: 0, after: 120 }, children: [] });
  return [caption, tbl, after];
}

function figure(f) {
  figNo += 1;
  const buf = fs.readFileSync(path.join(ROOT, f.file));
  const w = buf.readUInt32BE(16), h = buf.readUInt32BE(20);   // PNG header
  const width = f.width || 640;                               // px at 96 dpi; text width = 643 px
  return [
    new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 140, after: 60 },
      children: [new ImageRun({ type: "png", data: buf, transformation: { width, height: Math.round(width * h / w) } })] }),
    new Paragraph({ alignment: AlignmentType.LEFT, spacing: { before: 0, after: 180 },
      children: [new TextRun({ text: `Figure ${figNo}. `, font: FONT, size: 19, bold: true, color: ACCENT }),
        ...runs(f.caption, { size: 19, color: "444444" })] }),
  ];
}

const h1 = (n, text) => new Paragraph({
  heading: HeadingLevel.HEADING_1, keepNext: true, spacing: { before: 260, after: 100 },
  children: [new TextRun({ text: n ? `${n}.  ${text}` : text, font: FONT, size: 28, bold: true, color: ACCENT })],
});
const h2 = (n, text) => new Paragraph({
  heading: HeadingLevel.HEADING_2, keepNext: true, spacing: { before: 160, after: 60 },
  children: [new TextRun({ text: `${n}  ${text}`, font: FONT, size: 23, bold: true, color: "2E2E2E" })],
});
const bullet = (text) => new Paragraph({
  numbering: { reference: "dots", level: 0 }, alignment: AlignmentType.LEFT,
  spacing: { before: 0, after: 40, line: 259 }, children: runs(text),
});

function render(blocks) {
  const out = [];
  let n1 = 0, n2 = 0;
  for (const b of blocks) {
    if (b.h1) { n1 += 1; n2 = 0; out.push(h1(b.unnumbered ? "" : n1, b.h1)); }
    else if (b.h2) { n2 += 1; out.push(h2(`${n1}.${n2}`, b.h2)); }
    else if (b.p) out.push(para(b.p, b));
    else if (b.bullets) b.bullets.forEach(x => out.push(bullet(x)));
    else if (b.table) out.push(...table(b.table));
    else if (b.fig) out.push(...figure(b.fig));
    else if (b.refs) b.refs.forEach((r, i) => out.push(new Paragraph({
      spacing: { before: 0, after: 25, line: 240 }, indent: { left: 440, hanging: 440 },
      tabStops: [{ type: "left", position: 440 }], children: runs(`[${i + 1}]\t${r}`, { size: 18 }),
    })));
  }
  return out;
}

// ---------------------------------------------------------------- title block
const titleBlock = [
  new Paragraph({ spacing: { before: 0, after: 40 }, children: [
    new TextRun({ text: C.kicker, font: FONT, size: 19, color: "666666", allCaps: true, characterSpacing: 20 })] }),
  new Paragraph({ spacing: { before: 0, after: 80 }, children: [
    new TextRun({ text: C.title, font: FONT, size: 40, bold: true, color: ACCENT })] }),
  new Paragraph({ spacing: { before: 0, after: 40 }, children: C.authors.flatMap((a, i) => [
    new TextRun({ text: a[0], font: FONT, size: 21, bold: true }),
    new TextRun({ text: ` (${a[1]})`, font: FONT, size: 21, color: "555555" }),
    ...(i < C.authors.length - 1 ? [new TextRun({ text: "    ·    ", font: FONT, size: 21, color: "999999" })] : []),
  ]) }),
  new Paragraph({ spacing: { before: 0, after: 160 },
    border: { bottom: { style: BorderStyle.SINGLE, size: 12, color: ACCENT, space: 8 } },
    children: [new TextRun({ text: C.affiliation, font: FONT, size: 19, color: "555555" })] }),
  new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { before: 60, after: 60, line: 259 },
    shading: { type: ShadingType.CLEAR, color: "auto", fill: "F2F6FB" },
    children: [new TextRun({ text: "Abstract. ", font: FONT, size: 20, bold: true, color: ACCENT }),
      ...runs(C.abstract, { size: 20 })] }),
  new Paragraph({ spacing: { before: 0, after: 120 },
    children: [new TextRun({ text: "Keywords: ", font: FONT, size: 19, bold: true, color: ACCENT }),
      new TextRun({ text: C.keywords, font: FONT, size: 19, italics: true, color: "444444" })] }),
];

const header = new Header({ children: [new Paragraph({ alignment: AlignmentType.RIGHT, children: [
  new TextRun({ text: C.stamp, font: FONT, size: 16, color: "888888" })] })] });
const footer = new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [
  new TextRun({ children: ["Page ", PageNumber.CURRENT, " of ", PageNumber.TOTAL_PAGES], font: FONT, size: 16, color: "888888" })] })] });

const doc = new Document({
  creator: C.authors.map(a => a[0]).join(", "),
  title: C.title,
  styles: {
    default: { document: { run: { font: FONT, size: BODY } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 28, bold: true, color: ACCENT }, paragraph: { keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 23, bold: true }, paragraph: { keepNext: true, outlineLevel: 1 } },
    ],
  },
  numbering: { config: [{ reference: "dots", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•",
    alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 360, hanging: 220 } } } }] }] },
  sections: [{
    properties: { page: { size: { width: PAGE_W, height: PAGE_H },
      margin: { top: MARGIN, bottom: MARGIN, left: MARGIN, right: MARGIN, header: 560, footer: 560 } } },
    headers: { default: header }, footers: { default: footer },
    children: [...titleBlock, ...render(C.body)],
  }],
});

const out = path.join(__dirname, "CS370_CEP_Report.docx");
Packer.toBuffer(doc).then(b => { fs.writeFileSync(out, b); console.log("wrote", out, `(${tableNo} tables, ${figNo} figures)`); });
