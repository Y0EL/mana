/**
 * StatsBar — live counters for discovered entities and VT domain statuses.
 * No emojis — CSS-drawn indicators only.
 */
export default function StatsBar({ entities }) {
  const expos      = entities.filter(e => e.entity_type === "expo").length;
  const companies  = entities.filter(e => e.entity_type === "company").length;
  const safe       = entities.filter(e => e.vt_status === "safe").length;
  const suspicious = entities.filter(e => e.vt_status === "suspicious").length;
  const malicious  = entities.filter(e => e.vt_status === "malicious").length;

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
