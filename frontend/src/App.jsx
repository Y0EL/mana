import { useState, useEffect, useRef } from "react";
import AgentGraph from "./components/AgentGraph";
import EventFeed from "./components/EventFeed";
import NodeDetail from "./components/NodeDetail";
import Toolbar from "./components/Toolbar";
import StatsBar from "./components/StatsBar";
import EntityDetail from "./components/EntityDetail";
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
      events:       s.events       || [],
      agentStates:  s.agentStates  || {},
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
  const saved = loadSession();
  const [events, setEvents]               = useState(saved?.events         || []);
  const [agentStates, setAgentStates]     = useState(saved?.agentStates    || {});
  const [revealedAgents, setRevealedAgents] = useState(saved?.revealedAgents || new Set());
  const [selectedAgent, setSelectedAgent] = useState(null);
  const [connected, setConnected]         = useState(false);
  const [running, setRunning]             = useState(false);
  const [logOpen, setLogOpen]             = useState((saved?.events?.length || 0) > 0);
  const wsRef = useRef(null);

  // ── Entity discovery state ────────────────────────────────────────────────
  const [entities, setEntities]             = useState([]);
  const [entityFlashes, setEntityFlashes]   = useState({});  // agentRole → timestamp
  const [selectedEntity, setSelectedEntity] = useState(null);
  const [entityPanelOpen, setEntityPanelOpen] = useState(false);

  useEffect(() => {
    connect();
    // Load existing entities from DB on mount (page-refresh recovery)
    fetch(`${API_URL}/data/entities`)
      .then(r => r.ok ? r.json() : [])
      .then(data => {
        if (Array.isArray(data) && data.length > 0) {
          setEntities(data);
        }
      })
      .catch(() => {});
    return () => wsRef.current?.close();
  }, []);

  // Auto-save session ke localStorage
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

      // ── Entity discovery events ──────────────────────────────────────────
      if (evt.type === "entity_discovered") {
        const id = `${evt.name}_${evt.entity_type}`;
        setEntities(prev => {
          if (prev.find(en => en.id === id)) return prev;
          return [...prev, { ...evt, id }];
        });
        if (evt.agent) {
          setEntityFlashes(prev => ({ ...prev, [evt.agent]: Date.now() }));
        }
        return; // don't add to event feed
      }
      if (evt.type === "domain_checked") {
        setEntities(prev => prev.map(en => {
          if (!en.url) return en;
          try {
            const dom = new URL(en.url.startsWith("http") ? en.url : `https://${en.url}`).hostname.replace(/^www\./, "");
            return dom === evt.domain ? { ...en, vt_status: evt.vt_status } : en;
          } catch { return en; }
        }));
        return; // don't add to event feed
      }

      setEvents(prev => dedupeEvents([evt, ...prev]).slice(0, 300));
      if (evt.agent) {
        setRevealedAgents(prev => new Set([...prev, evt.agent]));
      }

      setAgentStates(prev => {
        const role = evt.agent || "";
        if (!role) return prev;
        const cur = prev[role] || { status: "idle", events: [] };

        // Track lastExpr separately so it persists across tool_start events
        // Priority: <expr> tag > Thought: section > keep previous
        let lastExpr = cur.lastExpr || null;
        if (evt.type === "llm_reply" && evt.output) {
          const { expr } = extractExpr(stripToolCallXml(evt.output || ""));
          if (expr) {
            lastExpr = expr;
          } else {
            const thought = extractThought(evt.output);
            if (thought) lastExpr = thought;
          }
        }
        // Reset expr when agent finishes
        if (evt.type === "agent_done") lastExpr = null;

        return {
          ...prev,
          [role]: {
            ...cur,
            status: evt.type === "agent_start" ? "working"
                  : evt.type === "agent_done"  ? "done"
                  : cur.status,
            lastEvent: evt,
            lastExpr,
            events: dedupeEvents([evt, ...(cur.events || [])]).slice(0, 80),
          },
        };
      });
      if (evt.type === "task_done") setRunning(false);
    };
  };

  const clearSession = () => {
    localStorage.removeItem(LS_KEY);
    setEvents([]); setAgentStates({}); setRevealedAgents(new Set());
    setSelectedAgent(null); setLogOpen(false);
    setEntities([]); setEntityFlashes({});
    setSelectedEntity(null); setEntityPanelOpen(false);
  };

  const runWorkflow = async (endpoint, domain, mode) => {
    setRunning(true);
    setLogOpen(true);
    setEvents([]);
    setAgentStates({});
    setSelectedAgent(null);
    setRevealedAgents(new Set());
    setEntities([]);
    setEntityFlashes({});
    setSelectedEntity(null);
    setEntityPanelOpen(false);
    await fetch(`${API_URL}/run/${endpoint}?domain=${encodeURIComponent(domain)}&mode=${mode}`, {
      method: "POST",
    });
  };

  const handleSelectAgent = (role) => {
    setSelectedAgent(prev => prev === role ? null : role);
    setEntityPanelOpen(false);
    setSelectedEntity(null);
    setLogOpen(false);
  };

  const handleSelectEntity = (entity) => {
    setSelectedEntity(entity);
    setEntityPanelOpen(true);
    setSelectedAgent(null);
    setLogOpen(false);
  };

  return (
    <div className="app">
      {/* Header */}
      <header className="header">
        <div className="header-left">
          <div className="logo">
            <span className="logo-dot" />
            <span className="logo-text">belum ada namanya</span>
          </div>
          <span className="header-sub">Multi-Agent System</span>
        </div>
        <div className="header-right">
          {events.length > 0 && (
            <>
              <button
                className={`log-toggle-btn ${logOpen ? "active" : ""}`}
                onClick={() => { setLogOpen(o => !o); setSelectedAgent(null); }}>
                {logOpen ? "Sembunyikan Log" : `Lihat Log (${events.length})`}
              </button>
              <button className="log-toggle-btn" onClick={clearSession} title="Hapus sesi ini">
                Reset
              </button>
            </>
          )}
          <div className={`conn-badge ${connected ? "conn-ok" : "conn-off"}`}>
            <span className="conn-dot" />
            {connected ? "ok" : "bentar..."}
          </div>
        </div>
      </header>

      {/* Toolbar */}
      <Toolbar onRun={runWorkflow} running={running} />

      {/* Stats Bar — shown only when entities discovered */}
      {entities.length > 0 && <StatsBar entities={entities} />}

      {/* Main — fullscreen graph + slide panel */}
      <div className="main">
        {/* Agent network + Entity map — always full width, shrinks when panel open */}
        <div className={`graph-panel ${logOpen || selectedAgent || entityPanelOpen ? "graph-shrink" : "graph-full"}`}>
          <div className="panel-label">
            Agent Network
            {entities.length > 0 && (
              <span className="entity-panel-count" style={{ marginLeft: 8 }}>
                + {entities.length} entity
              </span>
            )}
          </div>
          <AgentGraph
            agentStates={agentStates}
            selectedAgent={selectedAgent}
            onSelect={handleSelectAgent}
            revealedAgents={revealedAgents}
            entityFlashes={entityFlashes}
            entities={entities}
            selectedEntity={selectedEntity}
            onSelectEntity={handleSelectEntity}
          />
        </div>

        {/* Sliding right panel */}
        <div className={`side-panel ${logOpen || selectedAgent || entityPanelOpen ? "panel-open" : ""}`}>
          {entityPanelOpen && selectedEntity ? (
            <EntityDetail
              entity={selectedEntity}
              onClose={() => { setEntityPanelOpen(false); setSelectedEntity(null); }}
            />
          ) : selectedAgent ? (
            <NodeDetail
              agent={selectedAgent}
              state={agentStates[selectedAgent]}
              onClose={() => setSelectedAgent(null)}
            />
          ) : (
            <EventFeed events={events} running={running} />
          )}
        </div>
      </div>
    </div>
  );
}
