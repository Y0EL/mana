/**
 * DocumentsPanel.jsx — Panel Download Dokumen GSP
 *
 * 3 Section:
 *   1. Generate & Download Proposal (dengan form trigger)
 *   2. Download Deep Dive Reports
 *   3. Download PDF Surat (Correspondence)
 */
import { useState, useEffect, useCallback } from "react";

const API_URL = "http://localhost:8000";

const PROPOSAL_STATUS = {
  draft:     { label: "Draft",   cls: "ps-draft"  },
  qa_review: { label: "Review",  cls: "ps-review" },
  final:     { label: "Final",   cls: "ps-final"  },
  sent:      { label: "Terkirim",cls: "ps-sent"   },
};

export default function DocumentsPanel({ lastWsEvent }) {
  const [proposals,       setProposals]       = useState([]);
  const [companies,       setCompanies]       = useState([]);
  const [correspondence,  setCorrespondence]  = useState([]);
  const [loading,         setLoading]         = useState(true);

  // Proposal form state
  const [showForm,        setShowForm]        = useState(false);
  const [form,            setForm]            = useState({
    client_name:           "",
    opportunity:           "",
    source_a:              "",
    source_b:              "",
    solution_domain:       "",
    requirements:          "",
    target_client_context: "",
  });
  const [generating,      setGenerating]      = useState(false);
  const [genProgress,     setGenProgress]     = useState([]);  // BAB progress
  const [genMsg,          setGenMsg]          = useState("");

  // ── Fetch all data ────────────────────────────────────────────────────────
  const fetchAll = useCallback(async () => {
    try {
      const [pRes, cRes, corrRes] = await Promise.all([
        fetch(`${API_URL}/data/proposals`).then(r => r.ok ? r.json() : []),
        fetch(`${API_URL}/data/companies`).then(r => r.ok ? r.json() : []),
        fetch(`${API_URL}/data/correspondence`).then(r => r.ok ? r.json() : []),
      ]);
      setProposals(Array.isArray(pRes)    ? pRes    : []);
      setCompanies(Array.isArray(cRes)    ? cRes    : []);
      setCorrespondence(Array.isArray(corrRes) ? corrRes : []);
    } catch { /* ignore */ }
    finally { setLoading(false); }
  }, []);

  useEffect(() => { fetchAll(); }, [fetchAll]);

  // ── WS event handlers ─────────────────────────────────────────────────────
  useEffect(() => {
    if (!lastWsEvent) return;
    const { type } = lastWsEvent;

    if (type === "proposal_bab_done" && lastWsEvent.status === "done") {
      setGenProgress(prev => {
        const exists = prev.find(p => p.bab_number === lastWsEvent.bab_number);
        if (exists) return prev.map(p =>
          p.bab_number === lastWsEvent.bab_number
            ? { ...p, status: "done", word_count: lastWsEvent.word_count }
            : p
        );
        return [...prev, {
          bab_number: lastWsEvent.bab_number,
          bab_title:  lastWsEvent.bab_title,
          status:     "done",
          word_count: lastWsEvent.word_count || 0,
        }];
      });
    }

    if (type === "proposal_complete") {
      setGenerating(false);
      setGenMsg(`Proposal selesai! ${lastWsEvent.total_words?.toLocaleString() || "?"} kata, ${lastWsEvent.bab_count || 13} BAB.`);
      fetchAll();
    }

    if (type === "deep_dive_done") {
      fetchAll();
    }
  }, [lastWsEvent]);

  // ── Generate proposal ─────────────────────────────────────────────────────
  const handleGenerate = async () => {
    if (!form.client_name || !form.opportunity) {
      setGenMsg("Client Name dan Opportunity wajib diisi.");
      return;
    }
    setGenerating(true);
    setGenProgress([]);
    setGenMsg("Proposal workflow dimulai... agents sedang bekerja.");

    const params = new URLSearchParams({
      client_name:           form.client_name,
      opportunity:           form.opportunity,
      source_a:              form.source_a,
      source_b:              form.source_b,
      solution_domain:       form.solution_domain,
      requirements:          form.requirements,
      target_client_context: form.target_client_context,
    });

    try {
      const res = await fetch(`${API_URL}/run/proposal?${params}`, { method: "POST" });
      if (!res.ok) {
        const err = await res.json();
        setGenMsg(`Error: ${err.detail || "Gagal memulai workflow"}`);
        setGenerating(false);
      }
    } catch (e) {
      setGenMsg(`Error: ${e.message}`);
      setGenerating(false);
    }
  };

  const updateForm = (key, val) => setForm(prev => ({ ...prev, [key]: val }));

  return (
    <div className="docs-page">
      {/* ── SECTION 1: PROPOSALS ────────────────────────────────────────── */}
      <section className="docs-section">
        <div className="docs-section-header">
          <div className="docs-section-title">
            <span className="docs-icon docs-icon--proposal">📄</span>
            Proposal
            <span className="docs-count">{proposals.length}</span>
          </div>
          <button
            className={`docs-btn-toggle ${showForm ? "active" : ""}`}
            onClick={() => setShowForm(f => !f)}>
            {showForm ? "✕ Tutup" : "+ Generate Proposal Baru"}
          </button>
        </div>

        {/* Form generate */}
        {showForm && (
          <div className="docs-form">
            <div className="docs-form-grid">
              <FormField label="Nama Klien *" value={form.client_name}
                onChange={v => updateForm("client_name", v)}
                placeholder="contoh: BADAN NASIONAL PENANGGULANGAN TERORISME" />
              <FormField label="Opportunity *" value={form.opportunity}
                onChange={v => updateForm("opportunity", v)}
                placeholder="contoh: Platform Intelijen Terpadu 2026" />
              <FormField label="Sumber Teknologi A" value={form.source_a}
                onChange={v => updateForm("source_a", v)}
                placeholder="contoh: AI threat analysis and NLP processing" />
              <FormField label="Sumber Teknologi B" value={form.source_b}
                onChange={v => updateForm("source_b", v)}
                placeholder="contoh: Ground sensor network and IoT surveillance" />
              <FormField label="Solution Domain" value={form.solution_domain}
                onChange={v => updateForm("solution_domain", v)}
                placeholder="contoh: counter-terrorism intelligence" />
              <FormField label="Requirements" value={form.requirements}
                onChange={v => updateForm("requirements", v)}
                placeholder="Persyaratan khusus (opsional)" />
            </div>

            <button
              className="docs-btn docs-btn--primary"
              onClick={handleGenerate}
              disabled={generating || !form.client_name || !form.opportunity}>
              {generating ? "Generating..." : "Generate Proposal (13 BAB)"}
            </button>

            {genMsg && (
              <p className={`docs-gen-msg ${genMsg.startsWith("Error") || genMsg.startsWith("Client") ? "docs-gen-msg--err" : ""}`}>
                {genMsg}
              </p>
            )}

            {/* BAB progress */}
            {(generating || genProgress.length > 0) && (
              <div className="docs-bab-progress">
                <div className="docs-bab-progress-title">
                  Progress: {genProgress.filter(p => p.status === "done").length} / 13 BAB
                </div>
                <div className="docs-bab-list">
                  {genProgress.map(p => (
                    <div key={p.bab_number} className={`docs-bab-item ${p.status}`}>
                      <span className="docs-bab-check">✓</span>
                      <span className="docs-bab-title">{p.bab_title}</span>
                      {p.word_count > 0 && (
                        <span className="docs-bab-words">{p.word_count.toLocaleString()} kata</span>
                      )}
                    </div>
                  ))}
                  {generating && genProgress.length < 13 && (
                    <div className="docs-bab-item writing">
                      <span className="docs-bab-spinner" />
                      <span className="docs-bab-title">
                        BAB {genProgress.length + 1} sedang ditulis...
                      </span>
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>
        )}

        {/* Proposal list */}
        {loading ? (
          <div className="docs-loading">Memuat data...</div>
        ) : proposals.length === 0 ? (
          <div className="docs-empty">
            Belum ada proposal. Generate proposal pertama menggunakan form di atas.
          </div>
        ) : (
          <div className="docs-table-wrap">
            <table className="docs-table">
              <thead>
                <tr>
                  <th>Klien</th>
                  <th>Opportunity</th>
                  <th>Domain</th>
                  <th>Status</th>
                  <th>Tanggal</th>
                  <th>Download</th>
                </tr>
              </thead>
              <tbody>
                {proposals.map(p => {
                  const st = PROPOSAL_STATUS[p.status] || { label: p.status, cls: "ps-draft" };
                  return (
                    <tr key={p.id}>
                      <td className="docs-td-bold">{p.client_name || "—"}</td>
                      <td>{p.opportunity || "—"}</td>
                      <td className="docs-td-muted">{p.solution_domain || "—"}</td>
                      <td><span className={`docs-status ${st.cls}`}>{st.label}</span></td>
                      <td className="docs-td-muted">{p.created_at?.slice(0, 10) || "—"}</td>
                      <td className="docs-td-actions">
                        {p.has_pdf ? (
                          <a
                            className="docs-dl-btn docs-dl-btn--pdf"
                            href={`${API_URL}/data/proposals/${p.id}/download?format=pdf`}
                            target="_blank" rel="noopener noreferrer">
                            ↓ PDF
                          </a>
                        ) : (
                          <span className="docs-dl-btn docs-dl-btn--disabled">PDF —</span>
                        )}
                        {p.has_docx ? (
                          <a
                            className="docs-dl-btn docs-dl-btn--docx"
                            href={`${API_URL}/data/proposals/${p.id}/download?format=docx`}
                            target="_blank" rel="noopener noreferrer">
                            ↓ DOCX
                          </a>
                        ) : (
                          <span className="docs-dl-btn docs-dl-btn--disabled">DOCX —</span>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {/* ── SECTION 2: DEEP DIVE REPORTS ────────────────────────────────── */}
      <section className="docs-section">
        <div className="docs-section-header">
          <div className="docs-section-title">
            <span className="docs-icon">🔍</span>
            Deep Dive Intelligence Reports
            <span className="docs-count">{companies.filter(c => c.has_content).length}</span>
          </div>
        </div>

        {loading ? (
          <div className="docs-loading">Memuat data...</div>
        ) : companies.filter(c => c.has_content).length === 0 ? (
          <div className="docs-empty">
            Belum ada deep dive. Tandai correspondence sebagai "Sudah Dibalas" untuk memulai riset otomatis.
          </div>
        ) : (
          <div className="docs-table-wrap">
            <table className="docs-table">
              <thead>
                <tr>
                  <th>Perusahaan</th>
                  <th>Website</th>
                  <th>Status</th>
                  <th>Sections</th>
                  <th>Updated</th>
                  <th>PDF Report</th>
                </tr>
              </thead>
              <tbody>
                {companies.filter(c => c.has_content).map(c => (
                  <tr key={c.id}>
                    <td className="docs-td-bold">{c.company_name || "—"}</td>
                    <td className="docs-td-muted">
                      {c.website_url
                        ? <a href={c.website_url} target="_blank" rel="noopener noreferrer"
                            className="docs-link">{c.website_url.replace(/^https?:\/\//, "").slice(0, 30)}</a>
                        : "—"}
                    </td>
                    <td><span className="docs-status ps-final">{c.status}</span></td>
                    <td className="docs-td-muted">{c.sections?.length || 0} section</td>
                    <td className="docs-td-muted">{c.updated_at?.slice(0, 10) || "—"}</td>
                    <td className="docs-td-actions">
                      <a
                        className="docs-dl-btn docs-dl-btn--pdf"
                        href={`${API_URL}/data/company/${c.id}/generate-pdf`}
                        onClick={e => {
                          // POST endpoint tapi kita buka di tab baru untuk trigger download
                          e.preventDefault();
                          fetch(`${API_URL}/data/company/${c.id}/generate-pdf`, { method: "POST" })
                            .then(res => {
                              if (!res.ok) throw new Error("Gagal generate");
                              return res.blob();
                            })
                            .then(blob => {
                              const url = window.URL.createObjectURL(blob);
                              const a   = document.createElement("a");
                              a.href     = url;
                              a.download = `DeepDive_${(c.company_name || "report").replace(/\s/g, "_")}.pdf`;
                              a.click();
                              window.URL.revokeObjectURL(url);
                            })
                            .catch(err => alert(`Error: ${err.message}`));
                        }}>
                        ↓ Generate PDF
                      </a>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {/* ── SECTION 3: CORRESPONDENCE PDFS ──────────────────────────────── */}
      <section className="docs-section">
        <div className="docs-section-header">
          <div className="docs-section-title">
            <span className="docs-icon">✉️</span>
            Surat Korespondensi
            <span className="docs-count">{correspondence.length}</span>
          </div>
        </div>

        {loading ? (
          <div className="docs-loading">Memuat data...</div>
        ) : correspondence.length === 0 ? (
          <div className="docs-empty">
            Belum ada surat. Jalankan workflow korespondensi dari halaman Draft Board.
          </div>
        ) : (
          <div className="docs-table-wrap">
            <table className="docs-table">
              <thead>
                <tr>
                  <th>Perusahaan</th>
                  <th>Perihal</th>
                  <th>Nomor Surat</th>
                  <th>Status</th>
                  <th>Tanggal</th>
                  <th>PDF</th>
                </tr>
              </thead>
              <tbody>
                {correspondence.map(c => {
                  const st = { draft:"Draft", pending_review:"Pending", sent:"Terkirim",
                               replied:"Dibalas", closed:"Ditutup" }[c.status] || c.status;
                  const stCls = { sent:"ps-final", replied:"ps-sent",
                                  closed:"ps-sent", draft:"ps-draft",
                                  pending_review:"ps-review" }[c.status] || "ps-draft";
                  return (
                    <tr key={c.id}>
                      <td className="docs-td-bold">{c.recipient_org || `#${c.company_id}`}</td>
                      <td>{c.subject || "—"}</td>
                      <td className="docs-td-muted">{c.ref_no || "—"}</td>
                      <td><span className={`docs-status ${stCls}`}>{st}</span></td>
                      <td className="docs-td-muted">{c.created_at?.slice(0, 10) || "—"}</td>
                      <td className="docs-td-actions">
                        <a
                          className="docs-dl-btn docs-dl-btn--pdf"
                          href={`${API_URL}/data/correspondence/${c.id}/download`}
                          target="_blank" rel="noopener noreferrer">
                          ↓ PDF Surat
                        </a>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}

/* ── Reusable form field ─────────────────────────────────────────────────── */
function FormField({ label, value, onChange, placeholder }) {
  return (
    <div className="docs-form-field">
      <label className="docs-form-label">{label}</label>
      <input
        className="docs-form-input"
        value={value}
        onChange={e => onChange(e.target.value)}
        placeholder={placeholder}
      />
    </div>
  );
}
