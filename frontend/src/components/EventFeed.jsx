import { useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { parseTavilyResults, parseJinaResult, cleanText, toolLabel, formatToolInput, formatToolOutput, stripToolCallXml, isOnlyToolCallXml, extractExpr, stripExprPrefix } from "../utils/parsers";

// ── Shared atoms ───────────────────────────────────────────────────────────

/** Deteksi apakah teks mengandung markdown */
function hasMarkdown(text) {
  return /(\*\*|__|#{1,3} |\* |- |\[.+\]\(|`|\|.+\|)/m.test(text);
}

export function Expandable({ text, limit = 350, className = "bubble-text" }) {
  const [open, setOpen] = useState(false);
  const clean = cleanText(text);
  if (!clean) return null;
  const needs = clean.length > limit;
  const shown = open || !needs ? clean : clean.slice(0, limit) + "…";
  const isMd  = hasMarkdown(clean);

  return (
    <div>
      {isMd ? (
        <div className={`md-body ${className}`}>
          <ReactMarkdown remarkPlugins={[remarkGfm]}>{shown}</ReactMarkdown>
        </div>
      ) : (
        <p className={className} style={{ margin: 0 }}>{shown}</p>
      )}
      {needs && (
        <button className="exp-btn" onClick={() => setOpen(o => !o)}>
          {open ? "Sembunyikan" : "Lihat selengkapnya"}
        </button>
      )}
    </div>
  );
}

export function WebPreviewCard({ r }) {
  return (
    <a className="web-card" href={r.url} target="_blank" rel="noreferrer">
      <div className="web-card-top">
        <img
          className="web-favicon"
          src={`https://www.google.com/s2/favicons?domain=${r.domain}&sz=16`}
          alt=""
          onError={e => { e.target.style.display = "none"; }}
        />
        <span className="web-domain">{r.domain}</span>
      </div>
      <div className="web-title">{r.title}</div>
      {r.snippet && <p className="web-snippet">{r.snippet}{r.snippet.length >= 220 ? "…" : ""}</p>}
    </a>
  );
}

// ── Event card variants ────────────────────────────────────────────────────

function ToolRow({ evt }) {
  const isStart  = evt.type === "tool_start";
  const rawInput = evt.input  || "";
  const rawOut   = evt.output || "";

  const inputLabel  = isStart  ? formatToolInput(evt.tool, rawInput)  : null;
  const outputLabel = !isStart ? formatToolOutput(evt.tool, rawOut)   : null;
  const tavily      = !isStart ? parseTavilyResults(rawOut)           : null;
  const jina        = !isStart && !tavily ? parseJinaResult(rawOut)   : null;

  return (
    <div className={`tool-row fade-in ${isStart ? "tool-row-start" : "tool-row-done"}`}>
      <div className="tool-main">
        <div className="tool-header">
          <span className="tool-label">{isStart ? "memanggil" : "hasil"}</span>
          <span className="tool-name">{toolLabel(evt.tool)}</span>
          <span className="tool-agent">{evt.agent}</span>
          <span className="tool-time">{evt.timestamp}</span>
        </div>

        {isStart && inputLabel && (
          <p className="tool-input-label">{inputLabel}</p>
        )}

        {!isStart && outputLabel && (
          <p className="tool-input-label" style={{ color: "#15803d" }}>{outputLabel}</p>
        )}
        {!isStart && !outputLabel && tavily && (
          <div className="web-results">
            {tavily.slice(0, 4).map((r, i) => <WebPreviewCard key={i} r={r} />)}
            {tavily.length > 4 && <p className="web-more">+{tavily.length - 4} hasil lainnya</p>}
          </div>
        )}
        {!isStart && !outputLabel && jina && (
          <div className="web-results">
            {jina.map((r, i) => <WebPreviewCard key={i} r={r} />)}
          </div>
        )}
        {!isStart && !outputLabel && !tavily && !jina && rawOut && (
          <Expandable text={extractExpr(rawOut).clean} limit={200} className="tool-body" />
        )}
      </div>
    </div>
  );
}

function ThinkingBubble({ evt }) {
  const raw = evt.output || "";
  if (isOnlyToolCallXml(raw)) return null;
  const stripped = stripToolCallXml(raw);
  const { expr, clean } = extractExpr(stripped || "");
  if (!expr && !clean) return null;
  return (
    <div className="bubble-wrap fade-in">
      <div className="bubble-content">
        <div className="bubble-header">
          <span className="bubble-agent">{evt.agent}</span>
          <span className="bubble-badge">berpikir</span>
          <span className="bubble-time">{evt.timestamp}</span>
        </div>
        {expr && <div className="bubble-expr">{expr}</div>}
        {clean && <Expandable text={clean} limit={400} />}
      </div>
    </div>
  );
}

function AgentMilestone({ evt }) {
  const isStart = evt.type === "agent_start";
  const color   = isStart ? "#E8682A" : "#10B981";
  return (
    <div className="milestone fade-in" style={{ borderColor: color }}>
      <span className="milestone-name">{evt.agent}</span>
      <span className="milestone-label" style={{ color }}>{isStart ? "mulai bekerja" : "selesai"}</span>
      <span className="milestone-time">{evt.timestamp}</span>
    </div>
  );
}

function TaskCard({ evt }) {
  const isStart = evt.type === "task_start";
  const color   = isStart ? "#3B82F6" : "#6366F1";
  const body    = stripExprPrefix(extractExpr(stripToolCallXml(evt.output || evt.task || "") || "").clean);
  return (
    <div className="task-card fade-in" style={{ borderLeftColor: color }}>
      <div className="task-card-header">
        <span style={{ color, fontWeight: 700, fontSize: 10 }}>{isStart ? "Task baru" : "Task selesai"}</span>
        {evt.agent && <span className="task-agent">{evt.agent}</span>}
        <span className="task-time">{evt.timestamp}</span>
      </div>
      {body && <Expandable text={body} limit={180} className="task-body-text" />}
    </div>
  );
}

function EventItem({ evt }) {
  switch (evt.type) {
    case "llm_reply":   return <ThinkingBubble evt={evt} />;
    case "tool_start":
    case "tool_done":   return <ToolRow evt={evt} />;
    case "agent_start":
    case "agent_done":  return <AgentMilestone evt={evt} />;
    case "task_start":
    case "task_done":   return <TaskCard evt={evt} />;
    default:            return null;
  }
}

// ── Main ───────────────────────────────────────────────────────────────────

export default function EventFeed({ events, running }) {
  return (
    <div className="feed-wrap">
      <div className="feed-header">
        <span className="feed-title">Conversation Log</span>
        {running && <span className="feed-running"><span className="pulse-dot" /> Berjalan...</span>}
        <span className="feed-count">{events.length} event</span>
      </div>
      {events.length === 0 ? (
        <div className="feed-empty">Belum ada aktivitas. Jalankan workflow untuk memulai.</div>
      ) : (
        <div className="feed-list">
          {events.map((e, i) => <EventItem key={i} evt={e} />)}
        </div>
      )}
    </div>
  );
}
