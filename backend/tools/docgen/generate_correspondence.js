/**
 * generate_correspondence.js — GSP formal letter DOCX generator
 *
 * Reads JSON from stdin:
 * {
 *   recipient_name : "Bapak John Doe",
 *   recipient_org  : "PT Thales Indonesia",
 *   subject        : "Permohonan Informasi Produk Ground Radar",
 *   body           : "Dengan hormat, ...",
 *   ref_no         : "001/GSP/BI/IV/2026",
 *   lampiran       : "-",
 *   output_path    : "/abs/path/to/output.docx"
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
  AlignmentType, BorderStyle, WidthType, ShadingType,
  TabStopType, TabStopPosition,
  CRIMSON, DARK_RED, BLACK, OFF_WHITE, WHITE, GRAY_B, GRAY_TXT,
  GSP_NAME, GSP_ADDRESS, GSP_TEL, GSP_WEBSITE, GSP_DIRECTOR, GSP_TITLE,
  TW_LTR, borders, noBorder,
  body, sp, hrLine, buildNumbering, letterPageProps, todayStr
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

// ─── Helper: meta row (Nomor, Lampiran, Hal) ─────────────────────────────────
function metaRow(label, value, isBold = false, color = BLACK) {
  return new Paragraph({
    spacing: { before: 60, after: 40 },
    children: [
      new TextRun({ text: label.padEnd(12, ' '), size: 22, font: "Calibri", color: BLACK }),
      new TextRun({ text: ' : ', size: 22, font: "Calibri", color: BLACK }),
      new TextRun({ text: String(value), size: 22, font: "Calibri", bold: isBold, color }),
    ]
  });
}

// ─── Letterhead ───────────────────────────────────────────────────────────────
function buildLetterhead() {
  return [
    // GSP banner header
    new Paragraph({
      spacing: { before: 0, after: 40 },
      border: {
        bottom: { style: BorderStyle.THICK, size: 14, color: CRIMSON, space: 4 }
      },
      alignment: AlignmentType.CENTER,
      children: [new TextRun({ text: GSP_NAME, bold: true, size: 28, color: CRIMSON, font: "Calibri" })]
    }),
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { before: 40, after: 60 },
      children: [new TextRun({
        text: `${GSP_ADDRESS}`,
        size: 18, color: DARK_RED, font: "Calibri"
      })]
    }),
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { before: 0, after: 120 },
      children: [new TextRun({
        text: `Tel: ${GSP_TEL}  |  ${GSP_WEBSITE}`,
        size: 18, color: DARK_RED, font: "Calibri"
      })]
    }),
  ];
}

// ─── Main generate function ───────────────────────────────────────────────────
async function generate(data) {
  const {
    recipient_name = "",
    recipient_org  = "",
    subject        = "",
    body: bodyText = "",
    ref_no         = "",
    lampiran       = "-",
    output_path
  } = data;

  if (!output_path) throw new Error("output_path is required");

  const today = todayStr();
  const bodyParagraphs = String(bodyText).split(/\n\n+/).map(para => para.trim()).filter(Boolean);

  const children = [
    ...buildLetterhead(),

    // Date (right aligned)
    new Paragraph({
      alignment: AlignmentType.RIGHT,
      spacing: { before: 60, after: 120 },
      children: [new TextRun({ text: `Jakarta, ${today}`, size: 22, font: "Calibri", color: BLACK })]
    }),

    // Meta block
    ref_no   ? metaRow("Nomor", ref_no) : sp(0),
    metaRow("Lampiran", lampiran || "-"),
    metaRow("Hal", subject, true, CRIMSON),

    sp(120),

    // Recipient
    new Paragraph({
      spacing: { before: 60, after: 40 },
      children: [new TextRun({ text: "Kepada Yth.", size: 22, font: "Calibri", color: BLACK })]
    }),
    new Paragraph({
      spacing: { before: 0, after: 40 },
      children: [new TextRun({ text: String(recipient_name), size: 22, font: "Calibri", bold: true, color: BLACK })]
    }),
    new Paragraph({
      spacing: { before: 0, after: 40 },
      children: [new TextRun({ text: String(recipient_org), size: 22, font: "Calibri", color: BLACK })]
    }),
    new Paragraph({
      spacing: { before: 0, after: 120 },
      children: [new TextRun({ text: "di  —  Tempat", size: 22, font: "Calibri", color: GRAY_TXT })]
    }),

    hrLine(),
    sp(80),

    // Salutation
    new Paragraph({
      spacing: { before: 60, after: 100 },
      children: [new TextRun({ text: "Dengan hormat,", size: 22, font: "Calibri", color: BLACK })]
    }),

    // Body paragraphs
    ...bodyParagraphs.map(para => new Paragraph({
      alignment: AlignmentType.JUSTIFIED,
      spacing: { before: 60, after: 100, line: 276 },
      children: [new TextRun({ text: para, size: 22, font: "Calibri", color: BLACK })]
    })),

    sp(80),

    // Mandatory closing
    new Paragraph({
      alignment: AlignmentType.JUSTIFIED,
      spacing: { before: 60, after: 100, line: 276 },
      children: [new TextRun({
        text: "Demikian kami sampaikan, atas perhatian dan kerjasamanya kami ucapkan terima kasih.",
        size: 22, font: "Calibri", color: BLACK
      })]
    }),

    sp(160),

    // Signatory
    new Paragraph({
      spacing: { before: 60, after: 40 },
      children: [new TextRun({ text: "Hormat kami,", size: 22, font: "Calibri", color: BLACK })]
    }),
    new Paragraph({
      spacing: { before: 0, after: 40 },
      children: [new TextRun({ text: GSP_NAME, size: 22, font: "Calibri", bold: true, color: BLACK })]
    }),

    sp(600),  // signature space

    new Paragraph({
      spacing: { before: 0, after: 40 },
      children: [new TextRun({ text: GSP_DIRECTOR, size: 22, font: "Calibri", bold: true, color: BLACK })]
    }),
    new Paragraph({
      spacing: { before: 0, after: 40 },
      children: [new TextRun({ text: GSP_TITLE, size: 22, font: "Calibri", color: BLACK })]
    }),
  ];

  const doc = new Document({
    numbering: buildNumbering(),
    sections: [{
      properties: letterPageProps(),
      children
    }]
  });

  const outDir = path.dirname(output_path);
  if (!fs.existsSync(outDir)) fs.mkdirSync(outDir, { recursive: true });

  const buf = await Packer.toBuffer(doc);
  fs.writeFileSync(output_path, buf);
  return output_path;
}
