/**
 * gsp_brand.js — PT GSP brand constants + docx helper functions
 *
 * Adapted from pdmr_bab1.js reference.
 * Used by all GSP document generators.
 *
 * GSP Identity:
 *   PT GEMILANG SATRIA PERKASA
 *   Jl. Bangka Raya No.27 A, Pela Mampang, Jakarta Selatan 12720
 *   Tel: (021) 22715320 | www.gemilangsatriaperkasa.co.id
 *   Direktur: Eka Novriandy
 */
'use strict';

const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
  Header, Footer, AlignmentType, BorderStyle, WidthType,
  ShadingType, VerticalAlign, PageNumber, PageBreak, LevelFormat,
  TabStopType, TabStopPosition
} = require('docx');

// ─── Color constants ───────────────────────────────────────────────────────────
const CRIMSON   = "C41E3A";
const DARK_RED  = "8B0000";
const BLACK     = "0D0D0D";
const OFF_WHITE = "FAF8F5";
const WHITE     = "FFFFFF";
const GRAY      = "EEEEEE";
const GRAY_B    = "CCCCCC";
const GRAY_TXT  = "555555";

// ─── GSP Identity ─────────────────────────────────────────────────────────────
const GSP_NAME     = "PT GEMILANG SATRIA PERKASA";
const GSP_ADDRESS  = "Jl. Bangka Raya No.27 A, Pela Mampang, Jakarta Selatan 12720";
const GSP_TEL      = "(021) 22715320";
const GSP_WEBSITE  = "www.gemilangsatriaperkasa.co.id";
const GSP_DIRECTOR = "Eka Novriandy";
const GSP_TITLE    = "Direktur";

// ─── Page geometry (A4, Indonesian gov margins) ───────────────────────────────
// A4: 11906 x 16838 DXA
// Proposal: Top 2.5cm=1417, Bottom 2cm=1134, Left 3cm=1701, Right 2cm=1134
// Letter:   2.5cm all sides = 1417
const PAGE_W  = 11906;
const PAGE_H  = 16838;
const TW      = 9071;   // content width DXA (proposal)
const TW_LTR  = 9072;   // content width DXA (letter, 2.5cm margins)

// ─── Borders ──────────────────────────────────────────────────────────────────
const b1 = { style: BorderStyle.SINGLE, size: 4, color: GRAY_B };
const borders = { top: b1, bottom: b1, left: b1, right: b1 };
const noBorder = {
  top:    { style: BorderStyle.NONE },
  bottom: { style: BorderStyle.NONE },
  left:   { style: BorderStyle.NONE },
  right:  { style: BorderStyle.NONE }
};

// ─── Date helper ──────────────────────────────────────────────────────────────
const MONTHS_ID = [
  "Januari","Februari","Maret","April","Mei","Juni",
  "Juli","Agustus","September","Oktober","November","Desember"
];

function todayStr() {
  const d = new Date();
  return `${d.getDate()} ${MONTHS_ID[d.getMonth()]} ${d.getFullYear()}`;
}

// Roman numerals
const ROMAN = ["I","II","III","IV","V","VI","VII","VIII","IX","X",
               "XI","XII","XIII","XIV","XV","XVI","XVII","XVIII","XIX","XX"];

// ─── Cell helpers ─────────────────────────────────────────────────────────────
function hdrCell(text, w) {
  return new TableCell({
    width: { size: w, type: WidthType.DXA },
    borders,
    shading: { fill: CRIMSON, type: ShadingType.CLEAR },
    verticalAlign: VerticalAlign.CENTER,
    margins: { top: 80, bottom: 80, left: 140, right: 140 },
    children: [new Paragraph({
      alignment: AlignmentType.CENTER,
      children: [new TextRun({ text, bold: true, color: WHITE, size: 18, font: "Calibri" })]
    })]
  });
}

function bodyCell(text, w, bold = false, align = AlignmentType.LEFT) {
  return new TableCell({
    width: { size: w, type: WidthType.DXA },
    borders,
    margins: { top: 80, bottom: 80, left: 140, right: 140 },
    children: [new Paragraph({
      alignment: align,
      children: [new TextRun({ text: String(text), bold, size: 18, font: "Calibri", color: BLACK })]
    })]
  });
}

// ─── Paragraph helpers ────────────────────────────────────────────────────────
function bab(text) {
  return new Paragraph({
    spacing: { before: 400, after: 160 },
    border: { bottom: { style: BorderStyle.SINGLE, size: 8, color: CRIMSON, space: 6 } },
    children: [new TextRun({ text, bold: true, color: CRIMSON, size: 32, font: "Calibri" })]
  });
}

function sub1(text) {
  return new Paragraph({
    spacing: { before: 260, after: 100 },
    children: [new TextRun({ text, bold: true, color: CRIMSON, size: 24, font: "Calibri" })]
  });
}

function sub2(text) {
  return new Paragraph({
    spacing: { before: 180, after: 80 },
    children: [new TextRun({ text, bold: true, color: DARK_RED, size: 22, font: "Calibri" })]
  });
}

function body(text, opts = {}) {
  return new Paragraph({
    alignment: opts.center ? AlignmentType.CENTER : AlignmentType.JUSTIFIED,
    spacing: { before: 60, after: 100, line: 276 },
    children: [new TextRun({
      text: String(text),
      size:    opts.size  || 22,
      font:    "Calibri",
      color:   opts.color || BLACK,
      bold:    opts.bold  || false,
      italics: opts.italic || false
    })]
  });
}

function bullet(text) {
  return new Paragraph({
    spacing: { before: 40, after: 60, line: 260 },
    numbering: { reference: "bullets", level: 0 },
    children: [new TextRun({ text, size: 22, font: "Calibri", color: BLACK })]
  });
}

function sp(n = 160) {
  return new Paragraph({ spacing: { before: n, after: 0 }, children: [new TextRun("")] });
}

function pb() {
  return new Paragraph({ children: [new PageBreak()] });
}

function hrLine() {
  return new Paragraph({
    spacing: { before: 80, after: 80 },
    border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: CRIMSON, space: 4 } },
    children: [new TextRun("")]
  });
}

function captionPara(text) {
  return new Paragraph({
    alignment: AlignmentType.CENTER,
    spacing: { before: 60, after: 120 },
    children: [new TextRun({ text, italics: true, size: 18, color: GRAY_TXT, font: "Calibri" })]
  });
}

function coverTitle(text, size, color = CRIMSON, italic = false) {
  return new Paragraph({
    alignment: AlignmentType.CENTER,
    spacing: { before: 120, after: 60 },
    children: [new TextRun({ text, bold: true, size, color, font: "Calibri", italics: italic })]
  });
}

// ─── Table of Contents entry ──────────────────────────────────────────────────
function tocEntry(text, pageNum, indent = 0) {
  const indentDXA = indent * 360;
  return new Paragraph({
    spacing: { before: 40, after: 40 },
    tabStops: [{ type: TabStopType.RIGHT, position: TW, leader: TabStopType.DOT }],
    indent: { left: indentDXA },
    children: [
      new TextRun({
        text,
        size: indent === 0 ? 22 : 20,
        font: "Calibri",
        bold: indent === 0,
        color: indent === 0 ? CRIMSON : BLACK
      }),
      new TextRun({ text: `\t${pageNum}`, size: 20, font: "Calibri", color: GRAY_TXT })
    ]
  });
}

// ─── Header & Footer builders ─────────────────────────────────────────────────
function buildHeader(docLabel, monthYear) {
  return new Header({
    children: [
      new Paragraph({
        border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: CRIMSON, space: 4 } },
        spacing: { before: 0, after: 100 },
        tabStops: [{ type: TabStopType.RIGHT, position: TW }],
        children: [
          new TextRun({ text: `RAHASIA  |  ${docLabel}`, size: 16, color: "888888", font: "Calibri" }),
          new TextRun({ text: `\t${monthYear}`, size: 16, color: "888888", font: "Calibri" })
        ]
      })
    ]
  });
}

function buildFooter() {
  return new Footer({
    children: [
      new Paragraph({
        border: { top: { style: BorderStyle.SINGLE, size: 6, color: CRIMSON, space: 4 } },
        spacing: { before: 80, after: 0 },
        tabStops: [{ type: TabStopType.RIGHT, position: TW }],
        children: [
          new TextRun({ text: `RAHASIA — ${GSP_NAME}`, size: 16, color: CRIMSON, bold: true, font: "Calibri" }),
          new TextRun({ text: "\tHal. ", size: 16, color: GRAY_TXT, font: "Calibri" }),
          new TextRun({ children: [PageNumber.CURRENT], size: 16, color: GRAY_TXT, font: "Calibri" })
        ]
      })
    ]
  });
}

// ─── Numbering config ─────────────────────────────────────────────────────────
function buildNumbering() {
  return {
    config: [{
      reference: "bullets",
      levels: [{
        level: 0,
        format: LevelFormat.BULLET,
        text: "•",
        alignment: AlignmentType.LEFT,
        style: {
          paragraph: {
            indent: { left: 540, hanging: 300 },
            spacing: { before: 40, after: 60 }
          }
        }
      }]
    }]
  };
}

// ─── Section props (page size + margins) ─────────────────────────────────────
function proposalPageProps() {
  return {
    page: {
      size: { width: PAGE_W, height: PAGE_H },
      margin: { top: 1417, bottom: 1134, left: 1701, right: 1134 }
    }
  };
}

function letterPageProps() {
  return {
    page: {
      size: { width: PAGE_W, height: PAGE_H },
      margin: { top: 1417, bottom: 1134, left: 1417, right: 1417 }
    }
  };
}

// ─── Signatory block ──────────────────────────────────────────────────────────
function signatoryBlock() {
  const d = new Date();
  const city = "Jakarta";
  return [
    sp(160),
    hrLine(),
    sp(80),
    body("Demikian kami sampaikan, atas perhatian dan kerjasamanya kami ucapkan terima kasih."),
    sp(120),
    body("Hormat kami,"),
    body(GSP_NAME, { bold: true }),
    sp(600),
    body(GSP_DIRECTOR, { bold: true }),
    body(GSP_TITLE),
    body(`${city}, ${todayStr()}`, { color: GRAY_TXT }),
  ];
}

// ─── Markdown → docx paragraph renderer ─────────────────────────────────────
/**
 * Parse a Markdown text block and return array of docx Paragraph elements.
 * Handles: ## h2, ### h3, - bullet, 1. numbered, plain text, blank lines.
 */
function mdToParagraphs(text) {
  if (!text) return [];
  const lines = String(text).split('\n');
  const result = [];
  let buf = [];

  function flushBuf() {
    if (buf.length > 0) {
      const combined = buf.join(' ').trim();
      if (combined) result.push(body(combined));
      buf = [];
    }
  }

  for (const rawLine of lines) {
    const line = rawLine.trimEnd();
    const s = line.trim();

    if (!s) {
      flushBuf();
      result.push(sp(60));
      continue;
    }

    if (s.startsWith('## ')) {
      flushBuf();
      result.push(sub1(s.slice(3).trim()));
      continue;
    }
    if (s.startsWith('### ')) {
      flushBuf();
      result.push(sub2(s.slice(4).trim()));
      continue;
    }
    if (s.startsWith('#### ') || s.startsWith('# ')) {
      flushBuf();
      result.push(sub2(s.replace(/^#{1,6}\s+/, '').trim()));
      continue;
    }
    if (s.startsWith('- ') || s.startsWith('* ') || s.startsWith('• ')) {
      flushBuf();
      result.push(bullet(s.slice(2).trim()));
      continue;
    }
    if (/^\d+\.\s/.test(s)) {
      flushBuf();
      result.push(body(s));
      continue;
    }
    // Skip markdown table separator rows
    if (/^[\|:\-]+$/.test(s.replace(/\s/g, ''))) continue;
    // Render markdown tables as text
    if (s.startsWith('|') && s.endsWith('|')) {
      flushBuf();
      const cells = s.split('|').slice(1, -1).map(c => c.trim()).filter(Boolean);
      result.push(body(cells.join('  |  ')));
      continue;
    }
    // Plain text — buffer for paragraph merging
    buf.push(s.replace(/\*\*(.+?)\*\*/g, '$1').replace(/\*(.+?)\*/g, '$1').replace(/`(.+?)`/g, '$1'));
  }
  flushBuf();
  return result;
}

// ─── Exports ──────────────────────────────────────────────────────────────────
module.exports = {
  // docx constructors (re-export for convenience)
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
  Header, Footer, AlignmentType, BorderStyle, WidthType, ShadingType,
  VerticalAlign, PageNumber, PageBreak, LevelFormat, TabStopType, TabStopPosition,
  // GSP constants
  CRIMSON, DARK_RED, BLACK, OFF_WHITE, WHITE, GRAY, GRAY_B, GRAY_TXT,
  GSP_NAME, GSP_ADDRESS, GSP_TEL, GSP_WEBSITE, GSP_DIRECTOR, GSP_TITLE,
  PAGE_W, PAGE_H, TW, TW_LTR,
  b1, borders, noBorder, MONTHS_ID, ROMAN,
  // Helpers
  todayStr,
  hdrCell, bodyCell,
  bab, sub1, sub2, body, bullet, sp, pb, hrLine, captionPara, coverTitle,
  tocEntry, buildHeader, buildFooter, buildNumbering,
  proposalPageProps, letterPageProps, signatoryBlock, mdToParagraphs,
};
