/**
 * generate_deepdive.js — GSP Pre-Meeting Intelligence Briefing DOCX generator
 *
 * Reads JSON from stdin:
 * {
 *   company_name  : "PT Thales Indonesia",
 *   sections      : { "Profil Perusahaan": "content...", ... },
 *   output_path   : "/abs/path/to/output.docx"
 * }
 *
 * Prints output path to stdout on success.
 */
'use strict';

const fs   = require('fs');
const path = require('path');

const B = require('./gsp_brand');
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
  AlignmentType, BorderStyle, WidthType, ShadingType, PageBreak,
  CRIMSON, DARK_RED, BLACK, OFF_WHITE, WHITE, GRAY_B, GRAY_TXT,
  GSP_NAME, GSP_ADDRESS, GSP_TEL, GSP_WEBSITE, GSP_DIRECTOR, GSP_TITLE,
  TW, ROMAN, MONTHS_ID,
  borders,
  hdrCell, bodyCell,
  bab, sub1, sub2, body, bullet, sp, pb, hrLine, captionPara, coverTitle,
  buildHeader, buildFooter, buildNumbering,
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

// ─── Cover page (Intelligence Briefing style) ─────────────────────────────────
function buildCoverPage(company_name) {
  const d = new Date();
  const monthYear = `${MONTHS_ID[d.getMonth()]} ${d.getFullYear()}`;
  return [
    sp(1600),
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { before: 0, after: 80 },
      border: { bottom: { style: BorderStyle.SINGLE, size: 10, color: CRIMSON, space: 6 } },
      children: [new TextRun({ text: GSP_NAME, bold: true, size: 26, color: CRIMSON, font: "Calibri" })]
    }),
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { before: 60, after: 200 },
      children: [new TextRun({
        text: `${GSP_ADDRESS}  |  Tel: ${GSP_TEL}`,
        size: 20, color: DARK_RED, font: "Calibri"
      })]
    }),
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { before: 200, after: 80 },
      border: {
        top:    { style: BorderStyle.THICK, size: 14, color: CRIMSON },
        bottom: { style: BorderStyle.THICK, size: 14, color: CRIMSON }
      },
      children: [new TextRun({ text: "INTELLIGENCE BRIEFING", bold: true, size: 40, color: CRIMSON, font: "Calibri" })]
    }),
    sp(120),
    coverTitle("PRE-MEETING COMPANY INTELLIGENCE REPORT", 32),
    sp(60),
    coverTitle(String(company_name).toUpperCase(), 36, DARK_RED),
    sp(200),
    hrLine(),
    sp(80),
    body(`Tanggal: ${todayStr()}`, { center: true, color: GRAY_TXT }),
    body("Klasifikasi: INTERNAL — UNTUK PENGGUNAAN PT GSP", { center: true, color: CRIMSON, bold: true }),
    sp(120),
    hrLine(),
    sp(80),
    body("Disiapkan oleh:", { center: true }),
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { before: 60, after: 40 },
      children: [new TextRun({ text: GSP_NAME, bold: true, size: 24, color: CRIMSON, font: "Calibri" })]
    }),
    body("Tim Business Intelligence & Strategic Research", { center: true }),
    pb()
  ];
}

// ─── Section renderer ─────────────────────────────────────────────────────────
function buildSection(title, content, idx) {
  const r = ROMAN[idx] || String(idx + 1);
  return [
    bab(`BAB ${r} — ${String(title).toUpperCase()}`),
    sp(80),
    ...mdToParagraphs(content),
    pb()
  ];
}

// ─── Main generate function ───────────────────────────────────────────────────
async function generate(data) {
  const {
    company_name = "COMPANY",
    sections     = {},
    output_path
  } = data;

  if (!output_path) throw new Error("output_path is required");

  const d = new Date();
  const monthYear = `${MONTHS_ID[d.getMonth()]} ${d.getFullYear()}`;
  const docLabel  = `INTEL BRIEFING — ${String(company_name).slice(0, 50)}`;

  // Build header/footer for intelligence doc (INTERNAL not RAHASIA but same style)
  const B2 = require('./gsp_brand');
  const headerContent = B2.buildHeader(docLabel, monthYear);
  const footerContent = B2.buildFooter();

  const sectionEntries = Object.entries(sections).filter(([, v]) => v && String(v).trim());

  const mainChildren = [
    // Quick summary table if we have sections
    bab("DAFTAR ISI"),
    sp(60),
    ...sectionEntries.map(([title], i) => {
      const r = ROMAN[i] || String(i + 1);
      return new Paragraph({
        spacing: { before: 40, after: 40 },
        children: [new TextRun({
          text: `BAB ${r}  —  ${title}`,
          size: 22, font: "Calibri", bold: true, color: CRIMSON
        })]
      });
    }),
    pb(),
    ...sectionEntries.flatMap(([title, content], i) => buildSection(title, content, i)),
  ];

  const doc = new Document({
    numbering: buildNumbering(),
    sections: [
      { properties: proposalPageProps(), children: buildCoverPage(company_name) },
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
