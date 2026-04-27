/**
 * DraftBoard.jsx — Halaman Draft Email Korespondensi
 *
 * Menampilkan semua correspondence drafts yang dibuat agent.
 * User bisa:
 *   - Pilih Draft A atau Draft B (gaya formal vs value-driven)
 *   - Kirim email via SMTP (isi to_email) atau via contact form
 *   - Tandai sudah dibalas (auto-trigger deep dive)
 *   - Filter by status
 */
import { useState, useEffect, useCallback } from "react";

const API_URL = "http://localhost:8000";

const STATUS_LABELS = {
  draft:          { label: "Draft",           cls: "status-draft" },
  pending_review: { label: "Pending Review",  cls: "status-pending" },
  sent:           { label: "Terkirim",        cls: "status-sent" },
  replied:        { label: "Dibalas",         cls: "status-replied" },
  closed:         { label: "Ditutup",         cls: "status-closed" },
};

const FILTERS = [
  { value: "",               label: "Semua" },
  { value: "draft",          label: "Draft" },
  { value: "pending_review", label: "Pending" },
  { value: "sent",           label: "Terkirim" },
  { value: "replied",        label: "Dibalas" },
  { value: "closed",         label: "Ditutup" },
];

export default function DraftBoard({ lastWsEvent }) {
  const [items,          setItems]          = useState([]);
  const [selectedId,     setSelectedId]     = useState(null);
  const [detail,         setDetail]         = useState(null);
  const [filter,         setFilter]         = useState("");
  const [activeTab,      setActiveTab]      = useState("a");
  const [loadingList,    setLoadingList]    = useState(true);
  const [loadingDetail,  setLoadingDetail]  = useState(false);
  const [loadingAction,  setLoadingAction]  = useState(false);
  const [showSendForm,   setShowSendForm]   = useState(false);
  const [emailInput,     setEmailInput]     = useState("");
  const [actionMsg,      setActionMsg]      = useState(""); // feedback singkat

  // ── Fetch list ──────────────────────────────────────────────────────────
  const fetchList = useCallback(async () => {
    try {
      const url = filter
        ? `${API_URL}/data/correspondence?status=${filter}`
        : `${API_URL}/data/correspondence`;
      const data = await fetch(url).then(r => r.json());
      setItems(Array.isArray(data) ? data : []);
    } catch { /* ignore */ }
    finally   { setLoadingList(false); }
  }, [filter]);

  useEffect(() => {
    setLoadingList(true);
    fetchList();
  }, [fetchList]);

  // ── Refresh saat WS event korespondensi masuk ───────────────────────────
  useEffect(() => {
    if (!lastWsEvent) return;
    const relevant = [
      "correspondence_drafted",
      "correspondence_sent",
      "correspondence_replied",
    ];
    if (relevant.includes(lastWsEvent.type)) {
      fetchList();
      // refresh detail juga jika sedang buka item yang sama
      if (selectedId && detail?.id === selectedId) {
        fetchDetail(selectedId);
      }
    }
  }, [lastWsEvent]);

  // ── Fetch detail untuk item yang dipilih ────────────────────────────────
  const fetchDetail = async (id) => {
    setLoadingDetail(true);
    try {
      const data = await fetch(`${API_URL}/data/correspondence/${id}/detail`).then(r => r.json());
      setDetail(data);
      setActiveTab(data.selected_variant || "a");
    } catch { setDetail(null); }
    finally   { setLoadingDetail(false); }
  };

  const handleSelectCard = (id) => {
    if (selectedId === id) {
      setSelectedId(null);
      setDetail(null);
      setShowSendForm(false);
      setActionMsg("");
    } else {
      setSelectedId(id);
      setShowSendForm(false);
      setActionMsg("");
      fetchDetail(id);
    }
  };

  // ── Pilih variant A / B ─────────────────────────────────────────────────
  const handleSelectVariant = async (variant) => {
    if (!selectedId || loadingAction) return;
    setLoadingAction(true);
    setActionMsg("");
    try {
      const res = await fetch(
        `${API_URL}/data/correspondence/${selectedId}/select?variant=${variant}`,
        { method: "POST" }
      );
      if (res.ok) {
        await fetchList();
        await fetchDetail(selectedId);
        setActionMsg(`Draft ${variant.toUpperCase()} dipilih sebagai aktif.`);
      } else {
        setActionMsg("Gagal memilih variant.");
      }
    } catch { setActionMsg("Error: tidak bisa menghubungi server."); }
    finally   { setLoadingAction(false); }
  };

  // ── Kirim email ─────────────────────────────────────────────────────────
  const handleSend = async (useContactForm = false) => {
    if (!selectedId || loadingAction) return;
    setLoadingAction(true);
    setActionMsg("");
    try {
      const url = useContactForm
        ? `${API_URL}/data/correspondence/${selectedId}/send`
        : `${API_URL}/data/correspondence/${selectedId}/send?to_email=${encodeURIComponent(emailInput)}`;
      const res  = await fetch(url, { method: "POST" });
      const data = await res.json();
      if (data.success) {
        setActionMsg("Email berhasil dikirim!");
        setShowSendForm(false);
        setEmailInput("");
        await fetchList();
        await fetchDetail(selectedId);
      } else {
        setActionMsg(`Gagal: ${data.error || "unknown error"}`);
      }
    } catch { setActionMsg("Error: tidak bisa menghubungi server."); }
    finally   { setLoadingAction(false); }
  };

  // ── Update status ───────────────────────────────────────────────────────
  const handleUpdateStatus = async (status) => {
    if (!selectedId || loadingAction) return;
    setLoadingAction(true);
    setActionMsg("");
    try {
      const res = await fetch(
        `${API_URL}/data/correspondence/${selectedId}/status?status=${status}`,
        { method: "PUT" }
      );
      if (res.ok) {
        const label = STATUS_LABELS[status]?.label || status;
        setActionMsg(`Status diubah → ${label}${status === "replied" ? ". Deep dive otomatis dimulai." : "."}`);
        await fetchList();
        await fetchDetail(selectedId);
      } else {
        setActionMsg("Gagal memperbarui status.");
      }
    } catch { setActionMsg("Error: tidak bisa menghubungi server."); }
    finally   { setLoadingAction(false); }
  };

  // ── Render helpers ──────────────────────────────────────────────────────
  const filteredItems = items; // filter sudah di-apply ke API call
  const selectedItem  = items.find(i => i.id === selectedId);

  return (
    <div className="db-page">
      {/* ── List panel ──────────────────────────────────────────────── */}
      <div className={`db-list ${selectedId ? "db-list--narrow" : ""}`}>
        {/* Header + filter */}
        <div className="db-list-header">
          <div className="db-list-title">
            <span className="db-title-icon" />
            Draft Board
          </div>
          <div className="db-filters">
            {FILTERS.map(f => (
              <button
                key={f.value}
                className={`db-filter-btn ${filter === f.value ? "active" : ""}`}
                onClick={() => setFilter(f.value)}>
                {f.label}
              </button>
            ))}
          </div>
        </div>

        {/* List */}
        <div className="db-list-scroll">
          {loadingList ? (
            <div className="db-empty">
              <div className="db-empty-spinner" />
              <p>Memuat data...</p>
            </div>
          ) : filteredItems.length === 0 ? (
            <div className="db-empty">
              <div className="db-empty-icon" />
              <p className="db-empty-title">Belum ada draft</p>
              <p className="db-empty-sub">
                Jalankan workflow korespondensi untuk satu exhibitor, lalu draft email
                akan muncul di sini.
              </p>
            </div>
          ) : (
            filteredItems.map(item => (
              <CorrespondenceCard
                key={item.id}
                item={item}
                isSelected={selectedId === item.id}
                onClick={() => handleSelectCard(item.id)}
              />
            ))
          )}
        </div>
      </div>

      {/* ── Detail panel ────────────────────────────────────────────── */}
      <div className={`db-detail ${selectedId ? "db-detail--open" : ""}`}>
        {!selectedId ? (
          <div className="db-detail-empty">
            <div className="db-detail-empty-icon" />
            <p>Pilih salah satu draft untuk melihat isi lengkapnya</p>
          </div>
        ) : loadingDetail ? (
          <div className="db-detail-loading">
            <div className="db-empty-spinner" />
          </div>
        ) : detail ? (
          <DetailPanel
            item={selectedItem}
            detail={detail}
            activeTab={activeTab}
            setActiveTab={setActiveTab}
            showSendForm={showSendForm}
            setShowSendForm={setShowSendForm}
            emailInput={emailInput}
            setEmailInput={setEmailInput}
            loadingAction={loadingAction}
            actionMsg={actionMsg}
            setActionMsg={setActionMsg}
            onSelectVariant={handleSelectVariant}
            onSend={handleSend}
            onUpdateStatus={handleUpdateStatus}
            onClose={() => { setSelectedId(null); setDetail(null); setActionMsg(""); }}
          />
        ) : (
          <div className="db-detail-empty">
            <p>Gagal memuat detail.</p>
          </div>
        )}
      </div>
    </div>
  );
}

/* ── Correspondence card (list item) ────────────────────────────────────── */
function CorrespondenceCard({ item, isSelected, onClick }) {
  const st = STATUS_LABELS[item.status] || { label: item.status, cls: "status-draft" };

  return (
    <div
      className={`db-card ${isSelected ? "db-card--selected" : ""}`}
      onClick={onClick}>
      <div className="db-card-top">
        <span className="db-card-company">{item.recipient_org || `Exhibitor #${item.company_id}`}</span>
        <span className={`db-status-badge ${st.cls}`}>{st.label}</span>
      </div>

      <div className="db-card-subject">{item.subject || "(tanpa subjek)"}</div>

      <div className="db-card-meta">
        {item.ref_no && <span className="db-card-ref">{item.ref_no}</span>}
        {item.has_draft_b && (
          <span className="db-card-variants">
            <span className={`db-variant-dot ${item.selected_variant === "a" ? "active" : ""}`}>A</span>
            <span className={`db-variant-dot ${item.selected_variant === "b" ? "active" : ""}`}>B</span>
          </span>
        )}
        <span className="db-card-time">{item.created_at?.slice(0, 10) || ""}</span>
      </div>

      {item.body_a_preview && (
        <p className="db-card-preview">{item.body_a_preview}</p>
      )}
    </div>
  );
}

/* ── Detail panel ────────────────────────────────────────────────────────── */
function DetailPanel({
  item, detail, activeTab, setActiveTab,
  showSendForm, setShowSendForm, emailInput, setEmailInput,
  loadingAction, actionMsg, setActionMsg,
  onSelectVariant, onSend, onUpdateStatus, onClose,
}) {
  const st      = STATUS_LABELS[detail.status] || { label: detail.status, cls: "status-draft" };
  const bodyA   = detail.body_a || "";
  const bodyB   = detail.body_b || "";
  const hasDraftB = detail.has_draft_b || !!bodyB;
  const activeBody = activeTab === "b" ? bodyB : bodyA;
  const isSelectedA = detail.selected_variant === "a";
  const isSelectedB = detail.selected_variant === "b";

  return (
    <div className="db-detail-inner">
      {/* Header */}
      <div className="db-detail-header">
        <div className="db-detail-header-left">
          <span className="db-detail-company">
            {detail.recipient_org || `Exhibitor #${detail.company_id}`}
          </span>
          <span className={`db-status-badge ${st.cls}`}>{st.label}</span>
        </div>
        <button className="db-close-btn" onClick={onClose} title="Tutup">×</button>
      </div>

      {/* Subject + ref */}
      <div className="db-detail-subject-row">
        <span className="db-detail-subject">{detail.subject}</span>
        {detail.ref_no && <span className="db-detail-ref">{detail.ref_no}</span>}
      </div>

      {/* Draft tabs */}
      <div className="db-tabs">
        <button
          className={`db-tab ${activeTab === "a" ? "db-tab--active" : ""}`}
          onClick={() => setActiveTab("a")}>
          Draft A
          {isSelectedA && <span className="db-tab-selected-dot" title="Sedang aktif" />}
        </button>
        {hasDraftB && (
          <button
            className={`db-tab ${activeTab === "b" ? "db-tab--active" : ""}`}
            onClick={() => setActiveTab("b")}>
            Draft B
            {isSelectedB && <span className="db-tab-selected-dot" title="Sedang aktif" />}
          </button>
        )}
        <div className="db-tabs-spacer" />
        <span className="db-active-label">
          Aktif: Draft {detail.selected_variant?.toUpperCase() || "A"}
        </span>
      </div>

      {/* Draft body */}
      <div className="db-draft-body">
        {activeBody ? (
          <pre className="db-draft-text">{activeBody}</pre>
        ) : (
          <p className="db-draft-empty">Draft ini belum tersedia.</p>
        )}
      </div>

      {/* Action bar */}
      <div className="db-action-bar">
        {/* Pilih variant */}
        {activeTab === "a" && !isSelectedA && (
          <button
            className="db-action-btn db-action-btn--primary"
            onClick={() => onSelectVariant("a")}
            disabled={loadingAction}>
            Pilih Draft A sebagai aktif
          </button>
        )}
        {activeTab === "b" && hasDraftB && !isSelectedB && (
          <button
            className="db-action-btn db-action-btn--primary"
            onClick={() => onSelectVariant("b")}
            disabled={loadingAction}>
            Pilih Draft B sebagai aktif
          </button>
        )}

        {/* Kirim */}
        {(detail.status === "draft" || detail.status === "pending_review") && (
          <>
            {!showSendForm ? (
              <button
                className="db-action-btn db-action-btn--send"
                onClick={() => setShowSendForm(true)}
                disabled={loadingAction}>
                Kirim Email
              </button>
            ) : (
              <div className="db-send-form">
                <input
                  className="db-email-input"
                  type="email"
                  placeholder="Alamat email penerima"
                  value={emailInput}
                  onChange={e => setEmailInput(e.target.value)}
                  onKeyDown={e => e.key === "Enter" && emailInput && onSend(false)}
                />
                <button
                  className="db-action-btn db-action-btn--send"
                  onClick={() => emailInput && onSend(false)}
                  disabled={loadingAction || !emailInput}>
                  Kirim
                </button>
                <button
                  className="db-action-btn"
                  onClick={() => onSend(true)}
                  disabled={loadingAction}
                  title="Isi contact form di website perusahaan">
                  via Form
                </button>
                <button
                  className="db-action-btn db-action-btn--ghost"
                  onClick={() => { setShowSendForm(false); setEmailInput(""); setActionMsg(""); }}>
                  Batal
                </button>
              </div>
            )}
          </>
        )}

        {/* Tandai dibalas */}
        {detail.status === "sent" && (
          <button
            className="db-action-btn db-action-btn--replied"
            onClick={() => onUpdateStatus("replied")}
            disabled={loadingAction}>
            Tandai Sudah Dibalas
          </button>
        )}

        {/* Tutup */}
        {detail.status !== "closed" && detail.status !== "draft" && (
          <button
            className="db-action-btn db-action-btn--ghost"
            onClick={() => onUpdateStatus("closed")}
            disabled={loadingAction}>
            Tutup
          </button>
        )}

        {/* Download PDF Surat */}
        <a
          className="db-action-btn db-action-btn--pdf"
          href={`${API_URL}/data/correspondence/${detail.id}/download`}
          target="_blank"
          rel="noopener noreferrer"
          title="Generate dan download PDF surat resmi GSP">
          ↓ PDF Surat
        </a>
      </div>

      {/* Feedback message */}
      {actionMsg && (
        <div className={`db-action-msg ${actionMsg.startsWith("Gagal") || actionMsg.startsWith("Error") ? "db-action-msg--err" : "db-action-msg--ok"}`}>
          {actionMsg}
          <button className="db-action-msg-close" onClick={() => setActionMsg("")}>×</button>
        </div>
      )}

      {/* Timestamps */}
      <div className="db-detail-timestamps">
        {detail.created_at && <span>Dibuat: {detail.created_at}</span>}
        {detail.sent_at    && <span>Dikirim: {detail.sent_at}</span>}
        {detail.replied_at && <span>Dibalas: {detail.replied_at}</span>}
      </div>
    </div>
  );
}
