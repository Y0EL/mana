import { useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import {
  parseTavilyResults, parseJinaResult, toolLabel,
  formatToolInput, formatToolOutput,
  stripToolCallXml, isOnlyToolCallXml, extractExpr, stripExprPrefix,
} from "../utils/parsers";
import { WebPreviewCard } from "./EventFeed";

const STATUS_LABEL = {
  idle:    { text: "Menunggu",  color: "#94a3b8", bg: "#f8fafc" },
  working: { text: "Berjalan",  color: "#E8682A", bg: "#fff7f3" },
  done:    { text: "Selesai",   color: "#10B981", bg: "#f0fdf4" },
};

/** LLM reply → main thought bubble */
function ThoughtBubble({ evt }) {
  const raw = evt.output || "";
  if (isOnlyToolCallXml(raw)) return null;
  const stripped = stripToolCallXml(raw);
  if (!stripped) return null;

  const { expr, clean } = extractExpr(stripped);
  const [open, setOpen] = useState(false);
  const limit = 420;
  const needs = clean.length > limit;
  const shown = open || !needs ? clean : clean.slice(0, limit) + "…";

  return (
    <div className="nd-thought">
      {expr && <div className="nd-thought-expr">{expr}</div>}
      {clean && (
        <>
          <div className="nd-thought-text md-body">
            <ReactMarkdown remarkPlugins={[remarkGfm]}>{shown}</ReactMarkdown>
          </div>
          {needs && (
            <button className="exp-btn" onClick={() => setOpen(o => !o)}>
              {open ? "Sembunyikan" : "Lihat selengkapnya"}
            </button>
          )}
        </>
      )}
      <span className="nd-thought-ts">{evt.timestamp}</span>
    </div>
  );
}

/** Tool call → compact action chip */
function ActionChip({ evt }) {
  const isStart   = evt.type === "tool_start";
  const rawInput  = evt.input  || "";
  const rawOut    = evt.output || "";
  const label     = isStart
    ? (formatToolInput(evt.tool, rawInput) || toolLabel(evt.tool))
    : (formatToolOutput(evt.tool, rawOut) || null);

  const tavily = !isStart ? parseTavilyResults(rawOut) : null;
  const jina   = !isStart && !tavily ? parseJinaResult(rawOut) : null;

  // If tool_done has no human label and no web results, show raw briefly
  const fallback = !isStart && !label && !tavily && !jina ? rawOut.slice(0, 120) : null;

  return (
    <div className={`nd-chip ${isStart ? "nd-chip-start" : "nd-chip-done"}`}>
      <div className="nd-chip-row">
        <span className="nd-chip-icon">{isStart ? "→" : "✓"}</span>
        <span className="nd-chip-tool">{toolLabel(evt.tool)}</span>
        {label && <span className="nd-chip-label">{label}</span>}
        <span className="nd-chip-ts">{evt.timestamp}</span>
      </div>
      {!isStart && (tavily || jina) && (
        <div className="web-results nd-chip-results">
          {(tavily || jina).slice(0, 3).map((r, i) => <WebPreviewCard key={i} r={r} />)}
          {(tavily || jina).length > 3 && (
            <p className="web-more">+{(tavily || jina).length - 3} lainnya</p>
          )}
        </div>
      )}
      {fallback && <p className="nd-chip-fallback">{fallback}{rawOut.length > 120 ? "…" : ""}</p>}
    </div>
  );
}

/** Milestone divider — agent/task start/done */
function Milestone({ evt }) {
  const labels = {
    agent_start: { text: "Mulai bekerja", color: "#E8682A" },
    agent_done:  { text: "Selesai",       color: "#10B981" },
    task_start:  { text: "Task baru",     color: "#3B82F6" },
    task_done:   { text: "Task selesai",  color: "#6366F1" },
  };
  const m = labels[evt.type];
  const body = stripExprPrefix(extractExpr(stripToolCallXml(evt.output || evt.task || "")).clean);
  return (
    <div className="nd-milestone-row">
      <span className="nd-milestone-dot" style={{ background: m.color }} />
      <span className="nd-milestone-label" style={{ color: m.color }}>{m.text}</span>
      {body && !isOnlyToolCallXml(body) && (
        <span className="nd-milestone-body">{body.slice(0, 80)}</span>
      )}
      <span className="nd-chip-ts">{evt.timestamp}</span>
    </div>
  );
}

function StreamItem({ evt, agentColor }) {
  if (evt.type === "llm_reply") return <ThoughtBubble evt={evt} agentColor={agentColor} />;
  if (evt.type === "tool_start" || evt.type === "tool_done") return <ActionChip evt={evt} />;
  if (["agent_start","agent_done","task_start","task_done"].includes(evt.type)) return <Milestone evt={evt} />;
  return null;
}

export default function NodeDetail({ agent, state, onClose }) {
  const status     = state?.status || "idle";
  const statusMeta = STATUS_LABEL[status];
  const events     = state?.events || [];

  // Detect agent color from events
  const agentColor = "#E8682A";

  return (
    <div className="nd-wrap">
      <div className="nd-topbar">
        <div>
          <div className="nd-name">{agent}</div>
          <span className="nd-status-badge" style={{ color: statusMeta.color, background: statusMeta.bg }}>
            {statusMeta.text}
          </span>
        </div>
        <button className="nd-close" onClick={onClose}>x</button>
      </div>

      {events.length === 0 ? (
        <div className="nd-empty">Agent ini belum aktif.</div>
      ) : (
        <div className="nd-stream">
          {[...events].reverse().map((e, i) => (
            <StreamItem key={i} evt={e} agentColor={agentColor} />
          ))}
        </div>
      )}
    </div>
  );
}
