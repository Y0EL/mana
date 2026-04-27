/**
 * generate_correspondence_pdf.js — GSP formal letter PDF generator (pdf-lib)
 *
 * Reads JSON from stdin:
 * {
 *   recipient_name : "Bapak John Doe",
 *   recipient_org  : "PT Thales Indonesia",
 *   subject        : "Permohonan Informasi Produk Ground Radar",
 *   body           : "Dengan hormat, ...",
 *   ref_no         : "001/GSP/BI/IV/2026",
 *   lampiran       : "-",
 *   output_path    : "/abs/path/to/output.pdf"
 * }
 *
 * Prints output path to stdout on success.
 */
'use strict';

const fs   = require('fs');
const path = require('path');
const { PDFDocument, StandardFonts, rgb, degrees } = require('pdf-lib');

// ─── Constants ────────────────────────────────────────────────────────────────
// A4 in points: 595.28 x 841.89
const PW = 595.28;
const PH = 841.89;
const PT_PER_MM = 2.8346;

// Letter margins: 2.5cm = 70.87pt
const ML = 70.87;   // left margin
const MR = 70.87;   // right margin
const MT = 70.87;   // top margin (from top)
const MB = 70.87;   // bottom margin (from bottom)
const CW = PW - ML - MR;  // content width = 453.54

// Colors (0-1 range)
const C_CRIMSON  = rgb(196/255, 30/255, 58/255);
const C_DARKRED  = rgb(139/255, 0/255, 0/255);
const C_BLACK    = rgb(13/255, 13/255, 13/255);
const C_GRAY_TXT = rgb(85/255, 85/255, 85/255);
const C_GRAY_BDR = rgb(204/255, 204/255, 204/255);
const C_WHITE    = rgb(1, 1, 1);
const C_CRIMSON_BG = rgb(196/255, 30/255, 58/255);

// GSP Identity
const GSP_NAME     = "PT GEMILANG SATRIA PERKASA";
const GSP_ADDRESS  = "Jl. Bangka Raya No.27 A, Pela Mampang, Jakarta Selatan 12720";
const GSP_TEL      = "(021) 22715320";
const GSP_WEBSITE  = "www.gemilangsatriaperkasa.co.id";
const GSP_DIRECTOR = "Eka Novriandy";
const GSP_TITLE    = "Direktur";

const MONTHS_ID = [
  "Januari","Februari","Maret","April","Mei","Juni",
  "Juli","Agustus","September","Oktober","November","Desember"
];

function todayStr() {
  const d = new Date();
  return `${d.getDate()} ${MONTHS_ID[d.getMonth()]} ${d.getFullYear()}`;
}

// Sanitize to ASCII-safe text for standard PDF fonts
function safe(text) {
  return String(text)
    .replace(/[‘’]/g, "'")
    .replace(/[“”]/g, '"')
    .replace(/[–—]/g, '-')
    .replace(/…/g, '...')
    .replace(/[^\x00-\x7F]/g, c => {
      const map = { 'é':'e','è':'e','ê':'e','ë':'e','à':'a','â':'a','ä':'a',
                    'ô':'o','ö':'o','ü':'u','û':'u','ç':'c','ñ':'n','í':'i',
                    'ó':'o','ú':'u','á':'a','ã':'a','õ':'o','ý':'y','ÿ':'y' };
      return map[c] || '';
    });
}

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

// ─── Word wrap helper ────────────────────────────────────────────────────────
function wrapText(text, font, fontSize, maxWidth) {
  const words = text.split(' ');
  const lines = [];
  let current = '';

  for (const word of words) {
    const test = current ? `${current} ${word}` : word;
    const w = font.widthOfTextAtSize(test, fontSize);
    if (w > maxWidth && current) {
      lines.push(current);
      current = word;
    } else {
      current = test;
    }
  }
  if (current) lines.push(current);
  return lines;
}

// ─── PDF drawing context ─────────────────────────────────────────────────────
class PdfCtx {
  constructor(page, fonts) {
    this.page  = page;
    this.fonts = fonts;  // { regular, bold, italic, boldItalic }
    this.y     = PH - MT;  // current y from bottom (decreases as we go down)
  }

  // Convert "mm from top" to y coordinate from bottom
  mmFromTop(mm) { return PH - mm * PT_PER_MM; }

  // Move y down by pts
  down(pts) { this.y -= pts; }

  // Draw text, returns height used
  text(text, opts = {}) {
    const {
      size    = 10,
      bold    = false,
      italic  = false,
      color   = C_BLACK,
      x       = ML,
      maxW    = CW,
      center  = false,
      right   = false,
      lineH   = null,
    } = opts;

    const font = bold ? this.fonts.bold : (italic ? this.fonts.italic : this.fonts.regular);
    const lh   = lineH || size * 1.4;
    const cleanText = safe(text);

    if (!cleanText.trim()) {
      this.down(lh * 0.5);
      return;
    }

    const lines = wrapText(cleanText, font, size, maxW);
    for (const line of lines) {
      if (this.y - lh < MB) {
        // TODO: page overflow — for now clip
        break;
      }
      let drawX = x;
      if (center) {
        const tw = font.widthOfTextAtSize(line, size);
        drawX = x + (maxW - tw) / 2;
      } else if (right) {
        const tw = font.widthOfTextAtSize(line, size);
        drawX = x + maxW - tw;
      }
      this.page.drawText(line, { x: drawX, y: this.y - size, size, font, color });
      this.down(lh);
    }
  }

  // Draw horizontal line
  line(color = C_CRIMSON, thickness = 1) {
    this.page.drawLine({
      start: { x: ML,      y: this.y },
      end:   { x: PW - MR, y: this.y },
      thickness,
      color
    });
  }

  // Draw filled rectangle
  rect(x, y, w, h, color) {
    this.page.drawRectangle({ x, y, width: w, height: h, color });
  }

  // Add vertical space
  space(pts) { this.down(pts); }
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

  const pdfDoc = await PDFDocument.create();

  // Embed standard fonts
  const regular    = await pdfDoc.embedFont(StandardFonts.Helvetica);
  const bold       = await pdfDoc.embedFont(StandardFonts.HelveticaBold);
  const italic     = await pdfDoc.embedFont(StandardFonts.HelveticaOblique);
  const boldItalic = await pdfDoc.embedFont(StandardFonts.HelveticaBoldOblique);
  const fonts = { regular, bold, italic, boldItalic };

  const page = pdfDoc.addPage([PW, PH]);
  const ctx  = new PdfCtx(page, fonts);
  const today = todayStr();

  // ── LETTERHEAD BANNER ──────────────────────────────────────────────────────
  const bannerH = 26 * PT_PER_MM;
  ctx.rect(0, PH - bannerH, PW, bannerH, C_CRIMSON_BG);

  // GSP Name in banner
  page.drawText(safe(GSP_NAME), {
    x: ML, y: PH - 15 * PT_PER_MM,
    size: 13, font: bold, color: C_WHITE
  });

  // "GSP" logo box
  ctx.rect(PW - 40, PH - bannerH + 3, 34, bannerH - 6, rgb(139/255, 0, 0));
  const logoTw = bold.widthOfTextAtSize("GSP", 14);
  page.drawText("GSP", {
    x: PW - 40 + (34 - logoTw) / 2,
    y: PH - bannerH / 2 - 7,
    size: 14, font: bold, color: C_WHITE
  });

  // Address in banner
  const addrText = safe(`${GSP_ADDRESS}  |  Tel: ${GSP_TEL}  |  ${GSP_WEBSITE}`);
  page.drawText(addrText, {
    x: ML, y: PH - bannerH + 5,
    size: 7, font: regular, color: C_WHITE
  });

  // Set ctx.y below banner
  ctx.y = PH - bannerH - 6 * PT_PER_MM;

  // ── SEPARATOR ──────────────────────────────────────────────────────────────
  ctx.line(C_CRIMSON, 0.5);
  ctx.space(8 * PT_PER_MM);

  // ── DATE (right aligned) ──────────────────────────────────────────────────
  ctx.text(`Jakarta, ${today}`, { size: 10, right: true });
  ctx.space(6 * PT_PER_MM);

  // ── META BLOCK ────────────────────────────────────────────────────────────
  if (ref_no) {
    ctx.text(`Nomor     : ${safe(ref_no)}`, { size: 10 });
  }
  ctx.text(`Lampiran  : ${safe(lampiran || "-")}`, { size: 10 });

  // Hal (perihal) in bold crimson
  page.drawText("Hal       : ", {
    x: ML, y: ctx.y - 10,
    size: 10, font: regular, color: C_BLACK
  });
  const halPrefix = regular.widthOfTextAtSize("Hal       : ", 10);
  page.drawText(safe(subject), {
    x: ML + halPrefix, y: ctx.y - 10,
    size: 10, font: bold, color: C_CRIMSON
  });
  ctx.down(14);

  ctx.space(10 * PT_PER_MM);

  // ── RECIPIENT ─────────────────────────────────────────────────────────────
  ctx.text("Kepada Yth.", { size: 10 });
  ctx.text(safe(recipient_name), { size: 10, bold: true });
  ctx.text(safe(recipient_org),  { size: 10 });
  ctx.text("di  —  Tempat", { size: 10, color: C_GRAY_TXT });
  ctx.space(10 * PT_PER_MM);

  // ── THIN SEPARATOR ────────────────────────────────────────────────────────
  ctx.line(C_GRAY_BDR, 0.3);
  ctx.space(8 * PT_PER_MM);

  // ── BODY ──────────────────────────────────────────────────────────────────
  ctx.text("Dengan hormat,", { size: 10 });
  ctx.space(4 * PT_PER_MM);

  const bodyParas = String(bodyText).split(/\n\n+/).map(p => p.trim()).filter(Boolean);
  for (const para of bodyParas) {
    ctx.text(safe(para), { size: 10, maxW: CW, lineH: 15 });
    ctx.space(4 * PT_PER_MM);
  }

  ctx.space(4 * PT_PER_MM);

  // ── MANDATORY CLOSING ─────────────────────────────────────────────────────
  ctx.text(
    "Demikian kami sampaikan, atas perhatian dan kerjasamanya kami ucapkan terima kasih.",
    { size: 10, maxW: CW, lineH: 15 }
  );
  ctx.space(12 * PT_PER_MM);

  // ── SIGNATORY ─────────────────────────────────────────────────────────────
  ctx.text("Hormat kami,", { size: 10 });
  ctx.space(2 * PT_PER_MM);
  ctx.text(safe(GSP_NAME), { size: 10, bold: true });
  ctx.space(18 * PT_PER_MM);  // signature space

  ctx.text(safe(GSP_DIRECTOR), { size: 10, bold: true });
  ctx.text(safe(GSP_TITLE),    { size: 10 });
  ctx.text(safe(`Jakarta, ${today}`), { size: 9, color: C_GRAY_TXT });

  // ── FOOTER LINE ───────────────────────────────────────────────────────────
  ctx.y = MB + 8 * PT_PER_MM;
  ctx.line(C_CRIMSON, 0.5);
  ctx.space(2 * PT_PER_MM);
  ctx.text(
    `INTERNAL — ${safe(GSP_NAME)}  |  Hal. 1`,
    { size: 7, bold: true, color: C_CRIMSON, center: true }
  );

  // ── SAVE ──────────────────────────────────────────────────────────────────
  const outDir = path.dirname(output_path);
  if (!fs.existsSync(outDir)) fs.mkdirSync(outDir, { recursive: true });

  const pdfBytes = await pdfDoc.save();
  fs.writeFileSync(output_path, pdfBytes);
  return output_path;
}
