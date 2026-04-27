/**
 * StatsBar — live counters for discovered entities, VT domain statuses,
 * correspondence letters, and generated proposals.
 * No emojis — CSS-drawn indicators only.
 */
import { useState, useEffect } from "react";

const API_URL = "http://localhost:8000";

export default function StatsBar({ entities }) {
  const expos      = entities.filter(e => e.entity_type === "expo").length;
  const companies  = entities.filter(e => e.entity_type === "company").length;
  const safe       = entities.filter(e => e.vt_status === "safe").length;
  const suspicious = entities.filter(e => e.vt_status === "suspicious").length;
  const malicious  = entities.filter(e => e.vt_status === "malicious").length;

  const [corrCount,     setCorrCount]     = useState(null);
  const [proposalCount, setProposalCount] = useState(null);

  useEffect(() => {
    fetch(`${API_URL}/data/stats`)
      .then(r => r.ok ? r.json() : null)
      .then(d => {
        if (!d) return;
        if (d.correspondence_total != null) setCorrCount(d.correspondence_total);
        if (d.proposals_total      != null) setProposalCount(d.proposals_total);
      })
      .catch(() => {});
  }, []);

  return (
    <div className="stats-bar">
      <span className="stats-label">Discovered</span>
      <Pill shape="diamond" label="Expo"    count={expos}      cls="pill-expo" />
      <Pill shape="circle"  label="Company" count={companies}  cls="pill-company" />
      <div className="stats-sep" />
      <span className="stats-label">VirusTotal</span>
      <Pill shape="square" label="Safe"       count={safe}       cls="pill-safe" />
      <Pill shape="square" label="Suspicious" count={suspicious} cls="pill-suspicious" />
      <Pill shape="square" label="Malicious"  count={malicious}  cls="pill-malicious" />
      {(corrCount !== null || proposalCount !== null) && (
        <>
          <div className="stats-sep" />
          <span className="stats-label">DB</span>
          {corrCount     !== null && <Pill shape="circle"  label="Surat"    count={corrCount}     cls="pill-company" />}
          {proposalCount !== null && <Pill shape="diamond" label="Proposal" count={proposalCount} cls="pill-expo"    />}
        </>
      )}
    </div>
  );
}

function Pill({ shape, label, count, cls }) {
  return (
    <span className={`stats-pill ${cls}`}>
      <span className={`stats-pill-shape stats-pill-shape--${shape}`} />
      <span className="stats-pill-count">{count}</span>
      <span className="stats-pill-label">{label}</span>
    </span>
  );
}
