/**
 * EntityDetail — slide-in panel for a clicked entity node.
 * No emojis — uses CSS status indicators and clean text labels.
 */
import { useEffect, useState } from "react";

const API_URL = "http://localhost:8000";

const VT_META = {
  safe:       { label: "SAFE",       cls: "vt-safe",       desc: "Domain aman — tidak terdeteksi ancaman di VirusTotal." },
  suspicious: { label: "SUSPICIOUS", cls: "vt-suspicious", desc: "Domain mencurigakan — verifikasi sebelum bertransaksi." },
  malicious:  { label: "MALICIOUS",  cls: "vt-malicious",  desc: "Domain berbahaya — tidak disimpan ke database utama." },
  unknown:    { label: "UNKNOWN",    cls: "vt-unknown",    desc: "Domain belum di-scan atau API key VT tidak tersedia." },
};

const TYPE_LABELS = { expo: "EXPO", company: "COMPANY" };

function CopyBtn({ text }) {
  const [copied, setCopied] = useState(false);
  const copy = () => {
    navigator.clipboard?.writeText(text).catch(() => {});
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  };
  return (
    <button className="ed-copy-btn" onClick={copy} title="Salin ke clipboard">
      {copied ? "Copied" : "Copy"}
    </button>
  );
}

export default function EntityDetail({ entity, onClose }) {
  const [detail,  setDetail]  = useState(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!entity) return;
    setDetail(null);
    setLoading(true);
    fetch(
      `${API_URL}/data/entity-detail?name=${encodeURIComponent(entity.name)}&entity_type=${entity.entity_type}`
    )
      .then(r => r.ok ? r.json() : {})
      .then(data => { setDetail(data); setLoading(false); })
      .catch(() => setLoading(false));
  }, [entity?.id]);

  if (!entity) return null;

  const vt           = VT_META[entity.vt_status] || VT_META.unknown;
  const expoName     = detail?.expo_name  || entity.expo     || "";
  const location     = detail?.location   || entity.location || "";
  const products     = detail?.products_summary || "";
  const description  = detail?.description     || "";
  const companyCount = detail?.company_count;
  const href         = entity.url
    ? (entity.url.startsWith("http") ? entity.url : `https://${entity.url}`)
    : null;

  return (
    <div className="nd-wrap">

      {/* ── Header ─────────────────────────────────────────────────── */}
      <div className="nd-topbar">
        <div style={{ flex: 1, minWidth: 0 }}>

          {/* Name row */}
          <div className="nd-name" style={{ display: "flex", alignItems: "center", gap: 8 }}>
            {/* Type indicator: diamond for expo, circle for company */}
            <span className={`ed-type-icon ed-type-icon--${entity.entity_type}`} />
            <span style={{ flex: 1, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
              {entity.name}
            </span>
          </div>

          {/* Badge row */}
          <div style={{ display: "flex", alignItems: "center", gap: 6, marginTop: 5, flexWrap: "wrap" }}>
            <span className="nd-status-badge" style={{ background: "#f1f5f9", color: "#475569" }}>
              {TYPE_LABELS[entity.entity_type] || entity.entity_type}
            </span>
            <span className={`vt-badge ${vt.cls}`}>
              <span className={`vt-dot vt-dot--${entity.vt_status || "unknown"}`} />
              {vt.label}
            </span>
            {entity.entity_type === "expo" && companyCount > 0 && (
              <span className="nd-status-badge" style={{ background: "#ede9fe", color: "#6366f1" }}>
                {companyCount} companies
              </span>
            )}
          </div>
        </div>

        <button className="nd-close" onClick={onClose}>✕</button>
      </div>

      {/* ── Body ───────────────────────────────────────────────────── */}
      <div className="nd-stream">

        {/* URL */}
        {href && (
          <div className="ed-row">
            <span className="ed-key">URL</span>
            <div style={{ display: "flex", alignItems: "center", gap: 6, flex: 1, minWidth: 0 }}>
              <a href={href} target="_blank" rel="noopener noreferrer" className="ed-link"
                style={{ flex: 1, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                {entity.url}
              </a>
              <CopyBtn text={href} />
            </div>
          </div>
        )}

        {/* Expo source */}
        {expoName && (
          <div className="ed-row">
            <span className="ed-key">Expo</span>
            <span className="ed-val">{expoName}</span>
          </div>
        )}

        {/* Location */}
        {location && (
          <div className="ed-row">
            <span className="ed-key">Lokasi</span>
            <span className="ed-val">{location}</span>
          </div>
        )}

        {/* Agent */}
        <div className="ed-row">
          <span className="ed-key">Agent</span>
          <span className="ed-val" style={{ color: "#475569" }}>{entity.agent || "—"}</span>
        </div>

        {/* Timestamp */}
        <div className="ed-row">
          <span className="ed-key">Waktu</span>
          <span className="ed-val">{entity.timestamp || "—"}</span>
        </div>

        {/* Loading */}
        {loading && (
          <div style={{ padding: "10px 0", color: "#94a3b8", fontSize: 12, textAlign: "center" }}>
            <span className="spin" style={{ display: "inline-block", marginRight: 6 }}>◌</span>
            Memuat detail...
          </div>
        )}

        {/* Description */}
        {description && (
          <div className="ed-section">
            <div className="ed-section-title">Deskripsi</div>
            <div className="ed-section-body">{description}</div>
          </div>
        )}

        {/* Products */}
        {products && (
          <div className="ed-section">
            <div className="ed-section-title">Produk &amp; Solusi</div>
            <div className="ed-section-body">{products}</div>
          </div>
        )}

        {/* VT status block */}
        <div className={`ed-vt-block ${vt.cls}`}>
          <div className="ed-vt-header">
            <span className={`ed-vt-indicator ed-vt-indicator--${entity.vt_status || "unknown"}`} />
            <div>
              <div className="ed-vt-title">VirusTotal Status</div>
              <div className="ed-vt-status">{vt.label}</div>
            </div>
          </div>
          <div className="ed-vt-note">{vt.desc}</div>
          {entity.vt_status === "malicious" && (
            <div className="ed-vt-warn">Entitas ini tidak disimpan ke database utama.</div>
          )}
        </div>

        {/* Actions */}
        {href && (
          <div className="ed-actions">
            <a href={href} target="_blank" rel="noopener noreferrer" className="ed-action-btn ed-action-primary">
              Buka Website ↗
            </a>
            <button className="ed-action-btn"
              onClick={() => navigator.clipboard?.writeText(href).catch(() => {})}>
              Salin URL
            </button>
          </div>
        )}

      </div>
    </div>
  );
}
