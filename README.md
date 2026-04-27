# GSP Intelligence Multi-Agent System

Sistem multi-agent berbasis AI buat riset intelijen, korespondensi otomatis, dan pembuatan proposal teknis. Dibangun khusus untuk PT Gemilang Satria Perkasa (GSP) dalam konteks sales intelligence dan business development.

---

## Apa yang bisa sistem ini lakukan

**Orkestrasi** jalankan workflow riset expo/exhibitor secara otomatis dan lihat agent-agent bekerja secara real-time lewat graph visualisasi

**Draft Board** generate 2 draft surat korespondensi (pendekatan A dan B), pilih salah satu, kirim via email atau contact form, dan track statusnya sampai dibalas

**Deep Dive** begitu surat ditandai "sudah dibalas", sistem otomatis riset mendalam tentang perusahaan itu dan simpan hasilnya ke database, bisa di-download jadi PDF laporan intelijen

**Dashboard** analytics dari semua data yang sudah dikumpulkan

**Dokumen** satu tempat buat download semua output: proposal PDF/DOCX, deep dive PDF, dan surat korespondensi PDF

**Generate Proposal Otomatis** input dua sumber teknologi (source A dan source B), sistem riset keduanya, synthesis jadi produk C baru, lalu tulis proposal 13 BAB lengkap dan generate DOCX + PDF

---

## Tech Stack

| Layer | Teknologi |
|---|---|
| Backend API | FastAPI + Uvicorn |
| Agent Framework | CrewAI |
| LLM | OpenRouter (deepseek/deepseek-r1:free) |
| Database | PostgreSQL 15 |
| Cache + Queue | Redis 7 + Celery |
| Knowledge Base | ChromaDB |
| Search | Tavily + DuckDuckGo + Firecrawl |
| Threat Intel | VirusTotal API |
| Doc Generator | Node.js (pdf-lib + docx) |
| Frontend | React 19 + Vite + D3.js |
| Realtime | WebSocket |

---

## Prerequisites

Pastikan semua ini sudah terinstall sebelum mulai:

**Wajib:**
- Python 3.11 atau lebih baru
- Node.js 18 atau lebih baru
- Docker Desktop (untuk Redis + PostgreSQL)
- Git

**Opsional tapi sangat disarankan:**
- LibreOffice (untuk konversi DOCX ke PDF otomatis di proposal workflow). Download dari libreoffice.org dan install, lalu restart komputer. Kalau tidak ada, DOCX tetap bisa di-download, cuma PDF-nya tidak akan terbentuk otomatis.

---

## Setup Pertama Kali

### 1. Clone dan masuk ke folder

```bash
git clone <repo-url>
cd 123
```

### 2. Buat virtual environment Python

```bash
python -m venv .venv
.venv\Scripts\activate
cd backend
pip install -r requirements.txt
```

### 3. Install Node.js dependencies untuk doc generator

```bash
cd frontend
npm install
cd ..
```

Kalau ada folder `docgen/` di dalam backend, install juga:

```bash
cd backend/docgen
npm install
cd ../..
```

### 4. Setup file .env

File `.env` sudah ada di `backend/.env`. Isi bagian yang masih kosong:

```env
OPENROUTER_API_KEY=sk-or-...      # wajib, gratis di openrouter.ai
TAVILY_API_KEY=tvly-...           # wajib, gratis 1000 query/bulan
FIRECRAWL_API_KEY=fc-...          # wajib, gratis tier tersedia
VIRUSTOTAL_API_KEY=...            # wajib, gratis 500 req/hari

# Untuk fitur kirim email (opsional)
SMTP_USER=emailkamu@gmail.com
SMTP_PASS=xxxx xxxx xxxx xxxx    # Gmail App Password, bukan password biasa
```

Cara dapat Gmail App Password: Google Account > Security > 2-Step Verification > App Passwords > buat baru dengan nama bebas > copy 16 karakter yang muncul.

Model LLM sudah diset ke `deepseek/deepseek-r1:free` yang terbukti jalan. Jangan ganti ke model lain kecuali kamu yakin model itu ada di OpenRouter free tier.

---

## Cara Menjalankan

### Cara paling gampang (rekomendasi)

Double click `run_all.bat` dan tunggu sekitar 10 detik. Browser otomatis buka ke `http://localhost:5173`.

File ini akan buka 4 jendela terminal sekaligus:
- Docker (Redis + PostgreSQL)
- Celery workers
- Backend FastAPI di port 8000
- Frontend Vite di port 5173

### Kalau mau jalanin manual per bagian

```bash
# Terminal 1 infrastructure
docker-compose up -d redis postgres

# Terminal 2 celery
cd backend
celery -A celery_app worker -l info -c 4

# Terminal 3 backend
cd backend
python -m uvicorn api.main:app --reload --port 8000

# Terminal 4 frontend
cd frontend
npm run dev
```

### Pertama kali startup

Lihat log di window Backend, harus muncul:

```
[startup] create_all OK
[migrations] [ADD OK] proposals.solution_domain ...
```

Ini berarti database sudah otomatis terbentuk dan semua kolom sudah ter-update. Kalau ada error di sini, cek apakah PostgreSQL sudah running di Docker.

---

## Panduan Penggunaan

### Tab Orkestrasi

Tempat utama buat memulai semua workflow. Ada graph yang menampilkan semua agent dan koneksinya, dan feed log real-time saat agent bekerja.

**Workflow yang tersedia:**

Di toolbar atas, pilih domain lalu klik Run. Ada dua workflow utama:
- **Workflow I** scrape expo, temukan exhibitor, analisis domain VirusTotal
- **Full Workflow** Workflow I plus korespondensi otomatis

Setiap kali agent bekerja, node di graph akan menyala dan log muncul di panel kanan. Klik node agent buat lihat detail pikiran dan hasil kerjanya. Klik entity (company/expo) yang muncul di graph buat lihat data lengkapnya.

### Tab Draft Board

Setelah workflow korespondensi jalan, semua draft surat muncul di sini.

1. Klik salah satu surat dari list di kiri
2. Lihat dua draft (tab A dan tab B), pilih yang paling sesuai
3. Klik "Pilih Draft Ini" buat set sebagai draft aktif
4. Kalau mau kirim via email, isi alamat email dan klik Send
5. Kalau perusahaan sudah balas, klik "Sudah Dibalas" dan sistem otomatis trigger deep dive riset
6. Klik "Download PDF Surat" buat download versi PDF surat resmi GSP

### Tab Dokumen

Tiga section di sini:

**Proposal** klik "+ Generate Proposal Baru" untuk expand form. Isi:
- Nama Klien (wajib)
- Opportunity / nama proyek (wajib)
- Source A: teknologi pertama yang mau digabung
- Source B: teknologi kedua yang mau digabung
- Solution Domain: bidang solusi
- Requirements: syarat khusus jika ada

Klik Generate dan tunggu. Progress 13 BAB muncul real-time. Setelah selesai, proposal bisa di-download dalam format PDF atau DOCX.

**Deep Dive Intelligence Reports** muncul otomatis setelah ada surat yang ditandai "Sudah Dibalas". Klik "Generate PDF" buat download laporan intelijen perusahaan tersebut.

**Surat Korespondensi** semua surat yang pernah di-generate bisa di-download sebagai PDF resmi di sini.

### Tab Dashboard

Visualisasi data dari semua workflow yang sudah pernah jalan, termasuk funnel exhibitor, trend domain, dan statistik agent.

---

## API Documentation

Setelah backend jalan, buka `http://localhost:8000/docs` untuk Swagger UI lengkap dengan semua endpoint.

Endpoint utama:

| Method | Path | Fungsi |
|---|---|---|
| POST | /run/workflow-one | Jalankan workflow expo intel |
| POST | /run/full | Jalankan full workflow |
| POST | /run/correspondence | Generate draft surat untuk 1 exhibitor |
| POST | /run/proposal | Generate proposal 13 BAB |
| POST | /run/deep-dive | Trigger deep dive manual |
| GET | /data/correspondence | List semua surat |
| GET | /data/correspondence/{id}/download | Download PDF surat |
| GET | /data/proposals | List semua proposal |
| GET | /data/proposals/{id}/download | Download PDF atau DOCX proposal |
| GET | /data/companies | List company profile dengan deep dive |
| POST | /data/company/{id}/generate-pdf | Generate PDF deep dive report |
| GET | /data/stats | Statistik keseluruhan |
| WS | /ws/events | WebSocket stream untuk real-time events |

---

## Struktur Folder

```
123/
├── backend/
│   ├── agents/              # Semua agent CrewAI (master, intel, synthesis, dll)
│   ├── api/
│   │   └── main.py          # FastAPI app + semua endpoint
│   ├── config/
│   │   └── settings.py      # LLM config, paths, shared constants
│   ├── database/
│   │   ├── models.py        # SQLAlchemy models
│   │   ├── migrations.py    # ALTER TABLE migrations saat startup
│   │   └── repositories/    # Repo pattern per table
│   ├── tools/               # Semua tools yang dipakai agent
│   │   ├── doc_generator_tool.py   # Interface ke Node.js doc generator
│   │   ├── chromadb_tool.py        # Knowledge base query/store
│   │   ├── search_router.py        # Smart search routing
│   │   └── _event_emitter.py       # Emit WS events dari workflow
│   ├── workflows/           # Logic workflow per use case
│   │   ├── workflow_correspondence.py
│   │   ├── workflow_deep_dive.py
│   │   └── workflow_proposal.py
│   ├── scripts/
│   │   └── gen_proposal.py  # Script standalone test generate proposal
│   └── .env                 # API keys (jangan di-commit)
│
├── frontend/
│   └── src/
│       ├── pages/           # Orkestrasi, DraftBoard, Dashboard, DocumentsPanel
│       ├── components/      # AgentGraph, EventFeed, StatsBar, dll
│       ├── utils/           # parsers.js untuk parse output agent
│       ├── App.jsx          # Router shell + WebSocket shared state
│       └── App.css          # Semua styling (light theme)
│
├── docker-compose.yml       # Redis + PostgreSQL
├── run_all.bat              # Start semua sekaligus (rekomendasi)
├── run_backend.bat          # Start backend saja
├── run_frontend.bat         # Start frontend saja
└── run_celery.bat           # Start celery workers saja
```

---

## Agent yang Ada di Sistem

| Agent | Role | Dipakai di |
|---|---|---|
| Master Orchestrator | Koordinasi, planning, final review | Semua workflow |
| Company Intelligence Analyst | Riset perusahaan, produk, track record | Deep dive, proposal research |
| Product Innovation & Technology Synthesis Specialist | Gabungkan 2 teknologi jadi produk baru | Proposal workflow stage 2 |
| Technical & Commercial Proposal Specialist | Tulis konten proposal 13 BAB | Proposal workflow stage 3 |
| Intelligence Verification & QA Analyst | Verifikasi fakta, cek konsistensi | Semua workflow |
| Business Correspondence Specialist | Generate draft surat korespondensi | Correspondence workflow |
| Expo Scout | Scrape dan temukan expo relevan | Workflow I |
| Exhibitor Crawler | Ekstrak data exhibitor dari halaman expo | Workflow I |

---

## WebSocket Events

Frontend connect ke `ws://localhost:8000/ws/events` dan menerima semua event real-time. Kalau mau integrasi dari luar, kamu bisa subscribe ke WS ini dan handle event berikut:

| Event type | Kapan muncul |
|---|---|
| agent_start | Agent mulai mengerjakan task |
| agent_done | Agent selesai |
| llm_reply | LLM mengeluarkan output |
| entity_discovered | Expo atau company baru ditemukan |
| correspondence_drafted | Draft surat selesai dibuat |
| deep_dive_started | Riset perusahaan dimulai |
| deep_dive_done | Riset selesai, data tersimpan |
| proposal_started | Proposal workflow dimulai |
| proposal_synthesis_done | Produk C baru sudah di-synthesis |
| proposal_bab_done | Satu BAB proposal selesai ditulis |
| proposal_complete | Semua 13 BAB selesai, file siap download |

---

## Troubleshooting

**Backend tidak bisa start, error port 8000 sudah dipakai**

Cari process yang pakai port itu dan kill:
```powershell
netstat -ano | findstr :8000
Stop-Process -Id <PID> -Force
```

**Celery error "Connection refused" ke Redis**

Pastikan Docker Desktop running dan container Redis sudah up:
```bash
docker-compose up -d redis
```

**LLM tidak mau reply, error di output agent**

Cek `.env`, pastikan `OPENROUTER_API_KEY` valid dan model masih `deepseek/deepseek-r1:free`. Jangan pakai model yang tidak ada di free tier OpenRouter.

**Proposal generate tapi tidak ada PDF, cuma DOCX**

LibreOffice belum terinstall. Install dari libreoffice.org, restart komputer, dan coba lagi. Kalau tetap tidak mau, DOCX sudah bisa dipakai langsung atau buka manual di Word lalu save as PDF.

**Database error saat pertama startup**

Pastikan PostgreSQL running via Docker dan `DATABASE_URL` di `.env` sudah benar. Default sudah diset ke `postgresql://postgres:123@localhost:5432/gsp_db` yang sesuai dengan docker-compose.

**ChromaDB error saat agent jalan**

Folder `backend/knowledge_base/` harus bisa ditulis. Cek permission folder tersebut.

---

## Konfigurasi Model LLM

Model yang terbukti bekerja di OpenRouter free tier:

| Model | Keterangan |
|---|---|
| deepseek/deepseek-r1:free | Default dan paling stabil, 128k context |
| deepseek/deepseek-r1-0528:free | Versi terbaru DeepSeek R1 |
| meta-llama/llama-3.3-70b-instruct:free | Alternatif kalau DeepSeek down |
| google/gemma-3-27b-it:free | Lebih cepat, bagus untuk task ringan |

Ganti di `backend/.env`:
```env
OPENROUTER_MODEL_DEFAULT=deepseek/deepseek-r1:free
OPENROUTER_MODEL_HEAVY=deepseek/deepseek-r1:free
```

---

## Environment Variables Lengkap

| Variable | Wajib | Keterangan |
|---|---|---|
| OPENROUTER_API_KEY | Ya | API key dari openrouter.ai |
| OPENROUTER_MODEL_DEFAULT | Ya | Model untuk task ringan |
| OPENROUTER_MODEL_HEAVY | Ya | Model untuk proposal dan deep dive |
| TAVILY_API_KEY | Ya | Search API dari tavily.com |
| FIRECRAWL_API_KEY | Ya | Web crawling dari firecrawl.dev |
| VIRUSTOTAL_API_KEY | Ya | Threat intel dari virustotal.com |
| DATABASE_URL | Ya | PostgreSQL connection string |
| SMTP_HOST | Tidak | Default smtp.gmail.com |
| SMTP_PORT | Tidak | Default 587 |
| SMTP_USER | Tidak | Gmail address untuk kirim surat |
| SMTP_PASS | Tidak | Gmail App Password (16 karakter) |

---

*GSP Intelligence v1.0 PT Gemilang Satria Perkasa*
