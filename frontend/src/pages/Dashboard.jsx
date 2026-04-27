/**
 * Dashboard.jsx — Stats overview dengan filter periode
 *
 * Menampilkan:
 *   - Statistik korespondensi (difilter by periode: hari ini / bulan / tahun / total)
 *   - Statistik database (total, dari /data/stats)
 *   - Bar chart distribusi status
 */
import { useState, useEffect, useCallback } from "react";

const API_URL = "http://localhost:8000";

const PERIODS = [
  { value: "today",  label: "Hari Ini" },
  { value: "bulan",  label: "Bulan Ini" },
  { value: "tahun",  label: "Tahun Ini" },
  { value: "total",  label: "Total" },
];

function filterByPeriod(items, period) {
  if (period === "total" || !items?.length) return items || [];
  const now = new Date();
  return items.filter(item => {
    if (!item.created_at) return false;
    const d = new Date(item.created_at);
    if (period === "today") {
      return d.toDateString() === now.toDateString();
    }
    if (period === "bulan") {
      return d.getFullYear() === now.getFullYear() && d.getMonth() === now.getMonth();
    }
    if (period === "tahun") {
      return d.getFullYear() === now.getFullYear();
    }
    return true;
  });
}

export default function Dashboard({ lastWsEvent }) {
  const [stats,      setStats]      = useState(null);
  const [corrItems,  setCorrItems]  = useState([]);
  const [period,     setPeriod]     = useState("total");
  const [loading,    setLoading]    = useState(true);
  const [lastUpdate, setLastUpdate] = useState(null);

  const fetchData = useCallback(async () => {
    try {
      const [s, c] = await Promise.all([
        fetch(`${API_URL}/data/stats`).then(r => r.ok ? r.json() : {}),
        fetch(`${API_URL}/data/correspondence`).then(r => r.ok ? r.json() : []),
      ]);
      setStats(s);
      setCorrItems(Array.isArray(c) ? c : []);
      setLastUpdate(new Date().toLocaleTimeString("id-ID"));
    } catch { /* ignore */ }
    finally   { setLoading(false); }
  }, []);

  useEffect(() => {
    fetchData();
    // Auto-refresh setiap 30 detik
    const id = setInterval(fetchData, 30_000);
    return () => clearInterval(id);
  }, [fetchData]);

  // Refresh saat ada WS event relevan
  useEffect(() => {
    if (!lastWsEvent) return;
    const relevant = [
      "correspondence_drafted",
      "correspondence_sent",
      "correspondence_replied",
      "entity_discovered",
      "domain_checked",
    ];
    if (relevant.includes(lastWsEvent.type)) fetchData();
  }, [lastWsEvent, fetchData]);

  // ── Computed stats ─────────────────────────────────────────────────────
  const filtered    = filterByPeriod(corrItems, period);
  const totalCorr   = filtered.length;
  const draftCount  = filtered.filter(c => c.status === "draft").length;
  const sentCount   = filtered.filter(c => c.status === "sent").length;
  const repliedCount= filtered.filter(c => c.status === "replied").length;
  const closedCount = filtered.filter(c => c.status === "closed").length;

  const totalAll = corrItems.length;

  // Chart data — selalu dari total (untuk overview)
  const chartData = [
    { label: "Draft",   value: corrItems.filter(c => c.status === "draft").length,          color: "#94a3b8" },
    { label: "Pending", value: corrItems.filter(c => c.status === "pending_review").length,  color: "#f59e0b" },
    { label: "Terkirim",value: corrItems.filter(c => c.status === "sent").length,            color: "#3b82f6" },
    { label: "Dibalas", value: corrItems.filter(c => c.status === "replied").length,         color: "#10b981" },
    { label: "Ditutup", value: corrItems.filter(c => c.status === "closed").length,          color: "#6366f1" },
  ];
  const chartMax = Math.max(...chartData.map(d => d.value), 1);

  if (loading) {
    return (
      <div className="dash-loading">
        <div className="db-empty-spinner" />
        <p>Memuat dashboard...</p>
      </div>
    );
  }

  return (
    <div className="dash-page">
      {/* ── Period filter ──────────────────────────────────────────── */}
      <div className="dash-header">
        <div className="dash-header-left">
          <div className="dash-title-icon" />
          <span className="dash-title">Dashboard</span>
          {lastUpdate && (
            <span className="dash-last-update">Diperbarui {lastUpdate}</span>
          )}
        </div>
        <div className="dash-period-tabs">
          {PERIODS.map(p => (
            <button
              key={p.value}
              className={`period-btn ${period === p.value ? "period-btn--active" : ""}`}
              onClick={() => setPeriod(p.value)}>
              {p.label}
            </button>
          ))}
        </div>
      </div>

      <div className="dash-body">
        {/* ── Section: Korespondensi ────────────────────────────── */}
        <div className="dash-section">
          <div className="dash-section-title">Korespondensi</div>
          <div className="dash-cards">
            <StatCard
              label="Total Draft"
              value={totalCorr}
              sub={period === "total" ? "sejak awal" : PERIODS.find(p => p.value === period)?.label}
              color="blue"
            />
            <StatCard
              label="Terkirim"
              value={sentCount}
              sub="email dikirim"
              color="green"
            />
            <StatCard
              label="Dibalas"
              value={repliedCount}
              sub="vendor merespons"
              color="purple"
            />
            <StatCard
              label="Ditutup"
              value={closedCount}
              sub="selesai diproses"
              color="gray"
            />
          </div>
        </div>

        {/* ── Section: Database ─────────────────────────────────── */}
        {stats && (
          <div className="dash-section">
            <div className="dash-section-title">Database (Total)</div>
            <div className="dash-cards">
              <StatCard
                label="Expo Ditemukan"
                value={stats.expos || 0}
                sub="trade shows"
                color="indigo"
              />
              <StatCard
                label="Perusahaan"
                value={stats.companies || 0}
                sub="exhibitor + profil"
                color="blue"
              />
              <StatCard
                label="Domain Aman"
                value={stats.domains_safe || 0}
                sub="VT: safe"
                color="green"
              />
              <StatCard
                label="Domain Mencurigakan"
                value={(stats.domains_suspicious || 0) + (stats.domains_malicious || 0)}
                sub="suspicious + malicious"
                color="red"
              />
            </div>
          </div>
        )}

        {/* ── Section: Chart distribusi status ─────────────────── */}
        {totalAll > 0 && (
          <div className="dash-section">
            <div className="dash-section-title">
              Distribusi Status Korespondensi
              <span className="dash-section-sub"> (total {totalAll} item)</span>
            </div>
            <div className="dash-chart">
              {chartData.map(d => (
                <div key={d.label} className="chart-row">
                  <span className="chart-label">{d.label}</span>
                  <div className="chart-track">
                    <div
                      className="chart-bar"
                      style={{
                        width:      `${(d.value / chartMax) * 100}%`,
                        background: d.color,
                      }}
                    />
                  </div>
                  <span className="chart-value">{d.value}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* ── Section: Pipeline funnel ──────────────────────────── */}
        {totalAll > 0 && (
          <div className="dash-section">
            <div className="dash-section-title">Pipeline Overview</div>
            <div className="dash-funnel">
              <FunnelStep
                step="1"
                label="Vendor Ditemukan"
                value={stats?.companies || 0}
                color="#6366f1"
              />
              <div className="funnel-arrow">↓</div>
              <FunnelStep
                step="2"
                label="Draft Email Dibuat"
                value={corrItems.length}
                color="#3b82f6"
              />
              <div className="funnel-arrow">↓</div>
              <FunnelStep
                step="3"
                label="Email Terkirim"
                value={corrItems.filter(c => ["sent","replied","closed"].includes(c.status)).length}
                color="#10b981"
              />
              <div className="funnel-arrow">↓</div>
              <FunnelStep
                step="4"
                label="Vendor Merespons"
                value={corrItems.filter(c => ["replied","closed"].includes(c.status)).length}
                color="#f59e0b"
              />
            </div>
          </div>
        )}

        {/* Empty state */}
        {totalAll === 0 && !stats?.expos && (
          <div className="dash-empty">
            <div className="db-empty-icon" />
            <p className="db-empty-title">Belum ada data</p>
            <p className="db-empty-sub">
              Jalankan Workflow I di halaman Orkestrasi untuk mulai menemukan vendor,
              lalu buat draft korespondensi untuk mereka.
            </p>
          </div>
        )}
      </div>
    </div>
  );
}

/* ── Stat card ────────────────────────────────────────────────────────── */
function StatCard({ label, value, sub, color }) {
  const cls = {
    blue:   "stat-card--blue",
    green:  "stat-card--green",
    purple: "stat-card--purple",
    gray:   "stat-card--gray",
    indigo: "stat-card--indigo",
    red:    "stat-card--red",
  }[color] || "";

  return (
    <div className={`stat-card ${cls}`}>
      <div className="stat-card-value">{value.toLocaleString("id-ID")}</div>
      <div className="stat-card-label">{label}</div>
      {sub && <div className="stat-card-sub">{sub}</div>}
    </div>
  );
}

/* ── Funnel step ─────────────────────────────────────────────────────── */
function FunnelStep({ step, label, value, color }) {
  return (
    <div className="funnel-step">
      <div className="funnel-step-num" style={{ background: color }}>{step}</div>
      <div className="funnel-step-body">
        <span className="funnel-step-label">{label}</span>
        <span className="funnel-step-value" style={{ color }}>{value.toLocaleString("id-ID")}</span>
      </div>
    </div>
  );
}
