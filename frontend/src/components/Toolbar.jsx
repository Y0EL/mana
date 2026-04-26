/**
 * Toolbar — workflow trigger + mode selector
 */
import { useState } from "react";

const MODES = [
  { value: "rendah",   label: "Rendah",   desc: "Santai · Hemat quota · 5 exhibitor" },
  { value: "sedang",   label: "Sedang",   desc: "Normal · 15 exhibitor" },
  { value: "berpikir", label: "Berpikir", desc: "Cepat · Multi-timeline · 30 exhibitor" },
  { value: "kritikal", label: "Kritikal", desc: "Deep reasoning · Sub-agent · 50 exhibitor" },
];

const WORKFLOWS = [
  { endpoint: "workflow-one", label: "Workflow I", desc: "Expo Intel saja" },
  { endpoint: "full",         label: "Full",       desc: "Semua workflow + PDF" },
];

export default function Toolbar({ onRun, running }) {
  const [domain,   setDomain]   = useState("cyber security defense surveillance");
  const [mode,     setMode]     = useState("sedang");
  const [workflow, setWorkflow] = useState("workflow-one");

  const handleRun = () => {
    if (!running) onRun(workflow, domain, mode);
  };

  return (
    <div className="toolbar">
      <div className="tb-group">
        <label className="tb-label">Domain</label>
        <input
          className="tb-input"
          value={domain}
          onChange={e => setDomain(e.target.value)}
          placeholder="e.g. cyber security defense"
          disabled={running}
        />
      </div>

      <div className="tb-group">
        <label className="tb-label">Mode</label>
        <div className="tb-mode-list">
          {MODES.map(m => (
            <button key={m.value}
              className={`tb-mode-btn ${mode === m.value ? "active" : ""}`}
              onClick={() => !running && setMode(m.value)}
              disabled={running}
              title={m.desc}>
              {m.label}
            </button>
          ))}
        </div>
      </div>

      <div className="tb-group">
        <label className="tb-label">Workflow</label>
        <div className="tb-wf-list">
          {WORKFLOWS.map(w => (
            <button key={w.endpoint}
              className={`tb-wf-btn ${workflow === w.endpoint ? "active" : ""}`}
              onClick={() => !running && setWorkflow(w.endpoint)}
              disabled={running}
              title={w.desc}>
              {w.label}
            </button>
          ))}
        </div>
      </div>

      <button className={`tb-run ${running ? "tb-running" : ""}`} onClick={handleRun} disabled={running}>
        {running ? (
          <><span className="spin">◌</span> Berjalan...</>
        ) : (
          <><span>▶</span> Jalankan</>
        )}
      </button>
    </div>
  );
}
