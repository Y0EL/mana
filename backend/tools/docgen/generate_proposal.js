/**
 * generate_proposal.js — GSP Proposal DOCX generator
 *
 * Reads JSON from stdin:
 * {
 *   client_name     : "BADAN NASIONAL PENANGGULANGAN TERORISME",
 *   opportunity     : "ATLAS-BNPT Platform Intelijen 2026",
 *   solution_domain : "Counter-Terrorism Intelligence",
 *   chapters        : { "I. PENDAHULUAN": "markdown content...", ... },
 *   ref_no          : "GSP-PROP-202604-001",
 *   classification  : "RAHASIA",
 *   output_path     : "/abs/path/to/output.docx"
 * }
 *
 * Prints output path to stdout on success.
 * Exits code 1 on error (prints to stderr).
 */
'use strict';

const fs   = require('fs');
const path = require('path');

const B = require('./gsp_brand');
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
  AlignmentType, BorderStyle, WidthType, ShadingType, PageBreak,
  TabStopType,
  CRIMSON, DARK_RED, BLACK, OFF_WHITE, WHITE, GRAY_B, GRAY_TXT,
  GSP_NAME, GSP_ADDRESS, GSP_TEL, GSP_WEBSITE, GSP_DIRECTOR, GSP_TITLE,
  TW, ROMAN,
  borders, noBorder,
  hdrCell, bodyCell,
  bab, sub1, sub2, body, bullet, sp, pb, hrLine, captionPara, coverTitle,
  tocEntry, buildHeader, buildFooter, buildNumbering,
  proposalPageProps, signatoryBlock, mdToParagraphs, todayStr
} = B;

// ─── Read stdin ────────────────────────────────────────────────────────────────
let raw = '';
process.stdin.setEncoding('utf8');
process.stdin.on('data', chunk => { raw += chunk; });
process.stdin.on('end', () => {
  let data;
  try {
    data = JSON.parse(raw);
  } catch (e) {
    process.stderr.write(`JSON parse error: ${e.message}\n`);
    process.exit(1);
  }
  generate(data).then(outPath => {
    process.stdout.write(outPath + '\n');
  }).catch(e => {
    process.stderr.write(`Generation error: ${e.message}\n${e.stack}\n`);
    process.exit(1);
  });
});

// ─── Cover page ───────────────────────────────────────────────────────────────
function buildCoverPage(data) {
  const { client_name, opportunity, solution_domain, ref_no, classification } = data;
  const clf = classification || "RAHASIA";
  const d = new Date();
  const monthYear = `${B.MONTHS_ID[d.getMonth()]} ${d.getFullYear()}`;

  return [
    sp(1600),
    // GSP identity header
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { before: 0, after: 80 },
      border: { bottom: { style: BorderStyle.SINGLE, size: 10, color: CRIMSON, space: 6 } },
      children: [new TextRun({ text: GSP_NAME, bold: true, size: 26, color: CRIMSON, font: "Calibri" })]
    }),
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { before: 60, after: 200 },
      children: [new TextRun({ text: `${GSP_ADDRESS}  |  Tel: ${GSP_TEL}`, size: 20, color: DARK_RED, font: "Calibri" })]
    }),
    // PROPOSAL TEKNIS banner
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { before: 200, after: 80 },
      border: {
        top:    { style: BorderStyle.THICK, size: 14, color: CRIMSON },
        bottom: { style: BorderStyle.THICK, size: 14, color: CRIMSON }
      },
      children: [new TextRun({ text: "PROPOSAL TEKNIS DAN KOMERSIAL", bold: true, size: 40, color: CRIMSON, font: "Calibri" })]
    }),
    sp(120),
    coverTitle(String(opportunity).toUpperCase(), 36),
    solution_domain ? coverTitle(solution_domain, 28, DARK_RED, true) : sp(0),
    sp(120),
    hrLine(),
    sp(80),
    ref_no ? body(`Nomor Referensi: ${ref_no}`, { center: true, color: GRAY_TXT }) : sp(0),
    body(`${monthYear}`, { center: true, color: GRAY_TXT }),
    body(`Klasifikasi: ${clf}`, { center: true, color: CRIMSON, bold: true }),
    sp(120),
    hrLine(),
    sp(80),
    body("Diajukan kepada:", { center: true }),
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { before: 60, after: 40 },
      children: [new TextRun({ text: String(client_name).toUpperCase(), bold: true, size: 24, color: BLACK, font: "Calibri" })]
    }),
    sp(120),
    hrLine(),
    sp(80),
    body("Diajukan oleh:", { center: true }),
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { before: 60, after: 40 },
      children: [new TextRun({ text: GSP_NAME, bold: true, size: 24, color: CRIMSON, font: "Calibri" })]
    }),
    body(GSP_ADDRESS, { center: true }),
    body(`Tel: ${GSP_TEL}  |  ${GSP_WEBSITE}`, { center: true }),
    pb()
  ];
}

// ─── Table of Contents ────────────────────────────────────────────────────────
function buildTOC(chapters) {
  const chapterTitles = Object.keys(chapters);
  const rows = [];
  rows.push(bab("DAFTAR ISI"));
  rows.push(sp(60));
  chapterTitles.forEach((title, i) => {
    const r = ROMAN[i] || String(i + 1);
    rows.push(tocEntry(`BAB ${r}  —  ${cleanTitle(title)}`, String(i + 3)));
  });
  rows.push(tocEntry("PENUTUP", String(chapterTitles.length + 3)));
  rows.push(pb());
  return rows;
}

function cleanTitle(title) {
  // Strip leading roman numeral pattern like "I. " or "BAB I "
  return title.replace(/^(BAB\s+)?[IVXLCDM]+[.\s]+/i, '').trim() || title;
}

// ─── BAB chapter ─────────────────────────────────────────────────────────────
function buildChapter(title, content, idx) {
  const r = ROMAN[idx] || String(idx + 1);
  const cleanT = cleanTitle(title);
  return [
    bab(`BAB ${r} — ${cleanT}`),
    sp(80),
    ...mdToParagraphs(content),
    pb()
  ];
}

// ─── Main generate function ───────────────────────────────────────────────────
async function generate(data) {
  const {
    client_name = "KLIEN",
    opportunity = "PROPOSAL",
    solution_domain = "",
    chapters = {},
    ref_no = "",
    classification = "RAHASIA",
    output_path
  } = data;

  if (!output_path) throw new Error("output_path is required");

  const d = new Date();
  const monthYear = `${B.MONTHS_ID[d.getMonth()]} ${d.getFullYear()}`;
  const docLabel  = `PROPOSAL — ${String(opportunity).slice(0, 50)}`;

  const headerContent = buildHeader(docLabel, monthYear);
  const footerContent = buildFooter();

  const chapterEntries = Object.entries(chapters);
  const mainChildren = [
    ...buildTOC(chapters),
    ...chapterEntries.flatMap(([title, content], i) => buildChapter(title, content, i)),
    ...signatoryBlock(),
  ];

  const doc = new Document({
    numbering: buildNumbering(),
    sections: [
      // Section 1: Cover (no header/footer)
      {
        properties: proposalPageProps(),
        children: buildCoverPage(data)
      },
      // Section 2: Main body with header/footer
      {
        properties: proposalPageProps(),
        headers:  { default: headerContent },
        footers:  { default: footerContent },
        children: mainChildren
      }
    ]
  });

  const outDir = path.dirname(output_path);
  if (!fs.existsSync(outDir)) fs.mkdirSync(outDir, { recursive: true });

  const buf = await Packer.toBuffer(doc);
  fs.writeFileSync(output_path, buf);
  return output_path;
}
