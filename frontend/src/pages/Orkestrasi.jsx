/**
 * Orkestrasi.jsx — Orchestration board (agent network + event feed + entity detail)
 * Menerima shared state dari App.jsx via props.
 */
import { useState } from "react";
import AgentGraph   from "../components/AgentGraph";
import EventFeed    from "../components/EventFeed";
import NodeDetail   from "../components/NodeDetail";
import Toolbar      from "../components/Toolbar";
import StatsBar     from "../components/StatsBar";
import EntityDetail from "../components/EntityDetail";

export default function Orkestrasi({
  events,
  agentStates,
  revealedAgents,
  entities,
  entityFlashes,
  running,
  clearSession,
  runWorkflow,
}) {
  const [selectedAgent,   setSelectedAgent]   = useState(null);
  const [logOpen,         setLogOpen]         = useState(events.length > 0);
  const [selectedEntity,  setSelectedEntity]  = useState(null);
  const [entityPanelOpen, setEntityPanelOpen] = useState(false);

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

  const handleRun = async (endpoint, domain, mode) => {
    setLogOpen(true);
    setSelectedAgent(null);
    setSelectedEntity(null);
    setEntityPanelOpen(false);
    await runWorkflow(endpoint, domain, mode);
  };

  const panelOpen = logOpen || !!selectedAgent || entityPanelOpen;

  return (
    <>
      {/* Toolbar — workflow trigger */}
      <Toolbar onRun={handleRun} running={running} />

      {/* Stats bar — muncul saat ada entities */}
      {entities.length > 0 && <StatsBar entities={entities} />}

      {/* Main content */}
      <div className="main">
        {/* Graph panel */}
        <div className={`graph-panel ${panelOpen ? "graph-shrink" : "graph-full"}`}>
          {/* Label bar with inline controls */}
          <div className="panel-label">
            <span>Agent Network</span>
            {entities.length > 0 && (
              <span className="entity-panel-count" style={{ marginLeft: 8 }}>
                + {entities.length} entity
              </span>
            )}
            {events.length > 0 && (
              <div className="ork-log-controls">
                <button
                  className={`log-toggle-btn ${logOpen ? "active" : ""}`}
                  onClick={() => { setLogOpen(o => !o); setSelectedAgent(null); }}>
                  {logOpen ? "Sembunyikan Log" : `Log (${events.length})`}
                </button>
                <button
                  className="log-toggle-btn"
                  onClick={clearSession}
                  title="Hapus sesi ini">
                  Reset
                </button>
              </div>
            )}
          </div>

          {/* Agent + entity graph */}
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

        {/* Sliding side panel */}
        <div className={`side-panel ${panelOpen ? "panel-open" : ""}`}>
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
          ) : logOpen ? (
            <EventFeed events={events} running={running} />
          ) : null}
        </div>
      </div>
    </>
  );
}
