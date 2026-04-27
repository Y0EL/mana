/**
 * App.jsx Router shell + shared WebSocket
 * Tiga halaman: Orkestrasi · Draft Board · Dashboard
 */
import { useState, useEffect, useRef } from "react";
import Orkestrasi     from "./pages/Orkestrasi";
import DraftBoard     from "./pages/DraftBoard";
import Dashboard      from "./pages/Dashboard";
import DocumentsPanel from "./pages/DocumentsPanel";
import { dedupeEvents, extractExpr, extractThought, stripToolCallXml } from "./utils/parsers";
import "./App.css";

const WS_URL  = "ws://localhost:8000/ws/events";
const API_URL = "http://localhost:8000";
const LS_KEY  = "gsp_session";

function loadSession() {
  try {
    const raw = localStorage.getItem(LS_KEY);
    if (!raw) return null;
    const s = JSON.parse(raw);
    return {
      events:         s.events         || [],
      agentStates:    s.agentStates    || {},
      revealedAgents: new Set(s.revealedAgents || []),
    };
  } catch { return null; }
}

function saveSession(events, agentStates, revealedAgents) {
  try {
    localStorage.setItem(LS_KEY, JSON.stringify({
      events,
      agentStates,
      revealedAgents: [...revealedAgents],
    }));
  } catch {}
}

export default function App() {
  // ── Navigation ─────────────────────────────────────────────────────────────
  const [activePage,  setActivePage]  = useState("orkestrasi");
  const [draftBadge,  setDraftBadge]  = useState(0);
  const [docsBadge,   setDocsBadge]   = useState(0);
  const [lastWsEvent, setLastWsEvent] = useState(null);

  // ── Orkestrasi shared state ────────────────────────────────────────────────
  const saved = loadSession();
  const [events,         setEvents]         = useState(saved?.events         || []);
  const [agentStates,    setAgentStates]    = useState(saved?.agentStates    || {});
  const [revealedAgents, setRevealedAgents] = useState(saved?.revealedAgents || new Set());
  const [entities,       setEntities]       = useState([]);
  const [entityFlashes,  setEntityFlashes]  = useState({});
  const [connected,      setConnected]      = useState(false);
  const [running,        setRunning]        = useState(false);

  const wsRef         = useRef(null);
  const activePageRef = useRef(activePage);
  useEffect(() => { activePageRef.current = activePage; }, [activePage]);

  useEffect(() => {
    connect();
    // Entity TIDAK di-preload dari DB saat startup.
    // Entity hanya muncul via WS event "entity_discovered" saat workflow aktif.
    // Ini memastikan graph selalu fresh sesuai domain yang sedang dijalankan.
    return () => wsRef.current?.close();
  }, []);

  useEffect(() => {
    saveSession(events, agentStates, revealedAgents);
  }, [events, agentStates, revealedAgents]);

  const connect = () => {
    const ws = new WebSocket(WS_URL);
    wsRef.current = ws;
    ws.onopen  = () => setConnected(true);
    ws.onclose = () => { setConnected(false); setTimeout(connect, 3000); };
    ws.onmessage = (e) => {
      const evt = JSON.parse(e.data);

      // Broadcast ke child pages
      setLastWsEvent({ ...evt, _ts: Date.now() });

      // Badge Draft Board
      if (evt.type === "correspondence_drafted" && activePageRef.current !== "draft-board") {
        setDraftBadge(prev => prev + 1);
      }

      // Badge Documents (proposal_complete atau deep_dive_done)
      if (
        (evt.type === "proposal_complete" || evt.type === "deep_dive_done") &&
        activePageRef.current !== "documents"
      ) {
        setDocsBadge(prev => prev + 1);
      }

      // Entity discovery tidak masuk event feed
      if (evt.type === "entity_discovered") {
        const id = `${evt.name}_${evt.entity_type}`;
        setEntities(prev => {
          if (prev.find(en => en.id === id)) return prev;
          return [...prev, { ...evt, id }];
        });
        if (evt.agent) setEntityFlashes(prev => ({ ...prev, [evt.agent]: Date.now() }));
        return;
      }
      if (evt.type === "domain_checked") {
        setEntities(prev => prev.map(en => {
          if (!en.url) return en;
          try {
            const dom = new URL(
              en.url.startsWith("http") ? en.url : `https://${en.url}`
            ).hostname.replace(/^www\./, "");
            return dom === evt.domain ? { ...en, vt_status: evt.vt_status } : en;
          } catch { return en; }
        }));
        return;
      }

      // Agent events → Orkestrasi state
      setEvents(prev => dedupeEvents([evt, ...prev]).slice(0, 300));
      if (evt.agent) setRevealedAgents(prev => new Set([...prev, evt.agent]));

      setAgentStates(prev => {
        const role = evt.agent || "";
        if (!role) return prev;
        const cur = prev[role] || { status: "idle", events: [] };

        let lastExpr = cur.lastExpr || null;
        if (evt.type === "llm_reply" && evt.output) {
          const { expr } = extractExpr(stripToolCallXml(evt.output || ""));
          if (expr) { lastExpr = expr; }
          else { const t = extractThought(evt.output); if (t) lastExpr = t; }
        }
        if (evt.type === "agent_done") lastExpr = null;

        return {
          ...prev,
          [role]: {
            ...cur,
            status:    evt.type === "agent_start" ? "working"
                     : evt.type === "agent_done"  ? "done"
                     : cur.status,
            lastEvent: evt,
            lastExpr,
            events:    dedupeEvents([evt, ...(cur.events || [])]).slice(0, 80),
          },
        };
      });
      if (evt.type === "task_done") setRunning(false);
    };
  };

  const clearSession = () => {
    localStorage.removeItem(LS_KEY);
    setEvents([]); setAgentStates({}); setRevealedAgents(new Set());
    setEntities([]); setEntityFlashes({});
  };

  const runWorkflow = async (endpoint, domain, mode) => {
    setRunning(true);
    setEvents([]);
    setAgentStates({});
    setRevealedAgents(new Set());
    setEntities([]);
    setEntityFlashes({});
    await fetch(
      `${API_URL}/run/${endpoint}?domain=${encodeURIComponent(domain)}&mode=${mode}`,
      { method: "POST" }
    );
  };

  const handlePageChange = (page) => {
    setActivePage(page);
    if (page === "draft-board") setDraftBadge(0);
    if (page === "documents")   setDocsBadge(0);
  };

  return (
    <div className="app">
      {/* ── Header ──────────────────────────────────────────────────────── */}
      <header className="header">
        <div className="header-left">
          <div className="logo">
            <span className="logo-dot" />
            <span className="logo-text">GSP Intelligence</span>
          </div>
          <span className="header-sub">Multi-Agent System</span>
        </div>

        <nav className="nav-tabs">
          {[
            { id: "orkestrasi",  label: "Orkestrasi" },
            { id: "draft-board", label: "Draft Board" },
            { id: "dashboard",   label: "Dashboard" },
            { id: "documents",   label: "Dokumen" },
          ].map(tab => (
            <button
              key={tab.id}
              className={`nav-tab ${activePage === tab.id ? "nav-tab--active" : ""}`}
              onClick={() => handlePageChange(tab.id)}>
              {tab.label}
              {tab.id === "draft-board" && draftBadge > 0 && (
                <span className="nav-badge">{draftBadge}</span>
              )}
              {tab.id === "documents" && docsBadge > 0 && (
                <span className="nav-badge">{docsBadge}</span>
              )}
            </button>
          ))}
        </nav>

        <div className="header-right">
          <div className={`conn-badge ${connected ? "conn-ok" : "conn-off"}`}>
            <span className="conn-dot" />
            {connected ? "ok" : "bentar..."}
          </div>
        </div>
      </header>

      {/* ── Pages ───────────────────────────────────────────────────────── */}
      {activePage === "orkestrasi" && (
        <Orkestrasi
          events={events}
          agentStates={agentStates}
          revealedAgents={revealedAgents}
          entities={entities}
          entityFlashes={entityFlashes}
          running={running}
          clearSession={clearSession}
          runWorkflow={runWorkflow}
        />
      )}
      {activePage === "draft-board" && (
        <DraftBoard lastWsEvent={lastWsEvent} />
      )}
      {activePage === "dashboard" && (
        <Dashboard lastWsEvent={lastWsEvent} />
      )}
      {activePage === "documents" && (
        <DocumentsPanel lastWsEvent={lastWsEvent} />
      )}
    </div>
  );
}
