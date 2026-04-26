/** Parse Python dict repr ke JS object */
export function parsePythonDict(text) {
  if (!text || typeof text !== "string") return null;
  const t = text.trim();
  if (!t.startsWith("{") && !t.startsWith("[")) return null;
  try {
    const json = t
      .replace(/'/g, '"')
      .replace(/\bTrue\b/g, "true")
      .replace(/\bFalse\b/g, "false")
      .replace(/\bNone\b/g, "null");
    return JSON.parse(json);
  } catch { return null; }
}

/**
 * Extract "Thought: ..." section from a CrewAI ReAct LLM response.
 * Returns the thought text (without Thought: prefix) or null.
 * Strips <expr> tags and tool-call XML from the result.
 */
export function extractThought(text) {
  if (!text) return null;
  // Match Thought: ... up to Action: / Final Answer: / end
  const match = text.match(/Thought:\s*([\s\S]*?)(?=\nAction\s*:|Action\s*:|Final Answer\s*:|$)/i);
  if (!match) return null;
  const raw = match[1].trim();
  if (!raw) return null;
  // Strip <expr> tags (they're handled separately) and tool call XML
  const cleaned = raw
    .replace(/<expr>[\s\S]*?<\/expr>/g, "")
    .replace(/<tool_call>[\s\S]*?<\/tool_call>/g, "")
    .trim();
  // Must be at least a meaningful snippet
  return cleaned.length > 8 ? cleaned.slice(0, 140) : null;
}

/**
 * Extract <expr>...</expr> from agent output.
 * Returns { expr: string|null, clean: string } where clean = text without the expr tags.
 */
export function extractExpr(text) {
  if (!text) return { expr: null, clean: text };
  const matches = [];
  const clean = text.replace(/<expr>([\s\S]*?)<\/expr>/g, (_, inner) => {
    matches.push(inner.trim());
    return "";
  }).trim();
  const expr = matches.length ? matches.join(" … ") : null;
  return { expr, clean };
}

/**
 * Strip the EXPR_PREFIX instruction injected into task descriptions
 * "Awali dengan mengekspresikan perasaanmu dalam tag <expr>...</expr> sebelum mulai. Kemudian:"
 */
export function stripExprPrefix(text) {
  if (!text) return text;
  return text
    // format lama: "Awali dengan mengekspresikan..."
    .replace(/^Awali dengan mengekspresikan[\s\S]*?Kemudian.*?:\s*/i, "")
    // format baru: "Di Thought pertamamu, tulis..."
    .replace(/^Di Thought pertamamu[\s\S]*?Kemudian.*?:\s*/i, "")
    .trim();
}

/** Strip <tool_call>...</tool_call> XML dan return teks bersih atau null */
export function stripToolCallXml(text) {
  if (!text) return text;
  const stripped = String(text)
    .replace(/<tool_call>[\s\S]*?<\/tool_call>/g, "")
    .trim();
  return stripped || null;
}

/** Cek apakah teks hanya berisi tool_call XML (tidak ada konten lain) */
export function isOnlyToolCallXml(text) {
  if (!text) return false;
  const stripped = stripToolCallXml(text);
  return !stripped;
}

/** Parse Tavily multi-result output */
export function parseTavilyResults(text) {
  if (!text || !text.includes("[via Tavily]")) return null;
  const blocks = text.split(/\n---\n/).filter(Boolean);
  const results = [];
  for (const block of blocks) {
    const titleM   = block.match(/Title:\s*(.+)/);
    const urlM     = block.match(/URL:\s*(\S+)/);
    const contentM = block.match(/Content:\s*([\s\S]+)/);
    if (!urlM) continue;
    const url = urlM[1].trim();
    let domain = "";
    try { domain = new URL(url).hostname.replace("www.", ""); } catch { domain = url; }
    results.push({
      title:   titleM   ? titleM[1].trim()         : domain,
      url,
      domain,
      snippet: contentM ? contentM[1].trim().slice(0, 220) : "",
    });
  }
  return results.length ? results : null;
}

/** Parse Jina crawl result: [via Jina] Title: ... URL Source: ... Markdown Content: ... */
export function parseJinaResult(text) {
  if (!text || !text.includes("[via Jina]")) return null;
  const titleM   = text.match(/Title:\s*(.+)/);
  const urlM     = text.match(/URL Source:\s*(\S+)/);
  const contentM = text.match(/Markdown Content:\s*([\s\S]+)/);
  if (!urlM) return null;
  const url = urlM[1].trim();
  let domain = "";
  try { domain = new URL(url).hostname.replace("www.", ""); } catch { domain = url; }
  // Strip markdown image syntax dari snippet
  const rawContent = contentM ? contentM[1].replace(/!\[.*?\]\(.*?\)/g, "").trim() : "";
  const snippet = rawContent.slice(0, 300);
  return [{
    title:   titleM ? titleM[1].trim() : domain,
    url,
    domain,
    snippet,
    isJina: true,
  }];
}

/** Bersihkan teks */
export function cleanText(text) {
  if (!text) return "";
  let t = String(text).trim();
  t = t.replace(/```[\w]*\n?/g, "").replace(/```/g, "");
  t = t.replace(/\\n/g, "\n").replace(/\\"/g, '"').replace(/\\t/g, "  ");
  return t;
}

/** Format tool input → kalimat manusia */
export function formatToolInput(toolName, rawInput) {
  if (!rawInput) return null;

  // Jeda Proses: {'seconds': '5'} → "Menunggu 5 detik"
  if (toolName === "delay_action") {
    const d = parsePythonDict(rawInput);
    const secs = d?.seconds || d?.duration || "";
    return secs ? `Menunggu ${secs} detik` : "Menunggu...";
  }

  const outer = parsePythonDict(rawInput);
  let data = outer;
  if (outer?.input_json) {
    try { data = JSON.parse(outer.input_json); } catch { data = outer; }
  }

  if (!data) {
    // plain string query
    const t = String(rawInput).trim();
    if (!t.startsWith("{")) return t.length < 200 ? `Mencari: ${t}` : null;
    return null;
  }

  const q = data.query || data.url || data.input;
  if (q) return `Mencari: ${q}`;

  switch (toolName) {
    case "db_save_expo":
    case "db_save_exhibitor":
    case "db_save_company": {
      const name = data.name || data.expo_name || data.company_name || "";
      const loc  = data.location || data.city || "";
      const url  = data.url || data.website_url || "";
      let out = name ? `Menyimpan: ${name}` : "";
      if (loc) out += ` — ${loc}`;
      if (url) out += `\n${url}`;
      return out || null;
    }
    case "db_check_domain": {
      const domain = data.domain || data.url || "";
      return domain ? `Memeriksa domain: ${domain}` : null;
    }
    case "kb_store": {
      const docId = data.doc_id || "";
      return docId ? `Menyimpan ke knowledge base: ${docId}` : "Menyimpan ke knowledge base";
    }
    case "kb_query": {
      const q2 = data.query || data.question || "";
      return q2 ? `Mencari di knowledge base: ${q2}` : null;
    }
    case "db_query_exhibitors": {
      const inp = data.input || data.expo_name || "";
      return inp === "all" || !inp ? "Mengambil semua exhibitor dari database" : `Mengambil exhibitor: ${inp}`;
    }
    default: {
      const keys = ["name", "domain", "query", "url", "doc_id", "expo_name"];
      for (const k of keys) {
        if (data[k]) return `${k}: ${data[k]}`;
      }
      return null;
    }
  }
}

/** Format tool output → kalimat manusia */
export function formatToolOutput(toolName, rawOutput) {
  if (!rawOutput) return null;
  const t = String(rawOutput).trim();

  // Jeda selesai
  if (toolName === "delay_action") {
    const m = t.match(/Delay ([\d.]+)/);
    return m ? `Selesai menunggu ${m[1]} detik` : "Jeda selesai";
  }

  // DB save patterns
  const savedMatch = t.match(/^(Expo|Exhibitor|Perusahaan|Company|KB).+disimpan.*\|\s*(.+)$/i);
  if (savedMatch) return `Berhasil disimpan: ${savedMatch[2].trim()}`;

  const dupMatch = t.match(/sudah ada.*\|\s*(.+)$/i);
  if (dupMatch) return `Sudah ada di database: ${dupMatch[1].trim()}`;

  if (t.startsWith("BLOCKED:")) return `Diblokir (domain berbahaya): ${t.replace("BLOCKED:", "").trim()}`;

  const kbMatch = t.match(/tersimpan ke KB.*:\s*(.+)$/i);
  if (kbMatch) return `Disimpan ke knowledge base: ${kbMatch[1].trim()}`;

  return null;
}

/** Nama tool → label Bahasa Indonesia */
const TOOL_LABELS = {
  smart_web_search:          "Pencarian Web",
  smart_news_search:         "Pencarian Berita",
  multi_timeline_search:     "Pencarian Multi-Periode",
  smart_crawl:               "Kunjungi Website",
  db_save_expo:              "Simpan Expo ke DB",
  db_save_exhibitor:         "Simpan Exhibitor ke DB",
  db_save_company:           "Simpan Perusahaan ke DB",
  db_check_domain:           "Cek Domain (VirusTotal)",
  db_query_exhibitors:       "Ambil Data Exhibitor",
  db_log_action:             "Catat Aktivitas",
  kb_store:                  "Simpan ke Knowledge Base",
  kb_query:                  "Cari di Knowledge Base",
  get_current_date:          "Ambil Tanggal Hari Ini",
  delay_action:              "Jeda Proses",
  delegate_work_to_coworker: "Delegasi ke Agent Lain",
};

export function toolLabel(name) {
  if (!name) return "";
  return TOOL_LABELS[name] || name.replace(/_/g, " ");
}

/** Deduplicate events by composite key */
export function dedupeEvents(events) {
  const seen = new Set();
  return events.filter(e => {
    const key = `${e.timestamp}|${e.type}|${e.agent || ""}|${e.tool || ""}`;
    if (seen.has(key)) return false;
    seen.add(key);
    return true;
  });
}
