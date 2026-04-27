"""
gen_proposal.py — Full GSP Proposal Generator
==============================================
Jalankan dari folder backend/:
    python scripts/gen_proposal.py

Flow:
  1. LLM (via OpenRouter) menulis setiap BAB secara terpisah & mendalam
  2. Setiap BAB punya prompt khusus yang meminta tabel, sub-bab, detail teknis
  3. Semua BAB dikumpulkan → chapters dict
  4. doc_generator_tool.generate_proposal_docx() → .docx
  5. Cetak path hasil

Target: ~50+ halaman A4 proposal teknis GSP.
"""
from __future__ import annotations
import os, sys, time

# ── path setup ───────────────────────────────────────────────────────────────
BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BACKEND_DIR)

from dotenv import load_dotenv
load_dotenv(os.path.join(BACKEND_DIR, ".env"))

import openai

client = openai.OpenAI(
    base_url=os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1"),
    api_key=os.getenv("OPENROUTER_API_KEY"),
)
# Free models yang terbukti bekerja di OpenRouter:
# - deepseek/deepseek-r1:free         (128k ctx, bagus untuk long-form writing)
# - deepseek/deepseek-r1-0528:free    (versi terbaru)
# - meta-llama/llama-3.3-70b-instruct:free  (70B, solid)
# - google/gemma-3-27b-it:free        (27B, cepat)
MODEL = os.getenv("OPENROUTER_MODEL_HEAVY", "deepseek/deepseek-r1:free")

# ─────────────────────────────────────────────────────────────────────────────
#  PROPOSAL PARAMETERS — Edit sesuai kebutuhan
# ─────────────────────────────────────────────────────────────────────────────
PROPOSAL = {
    "client_name"     : "BADAN NASIONAL PENANGGULANGAN TERORISME (BNPT)",
    "opportunity"     : "Platform Intelijen Terpadu dan Kontra-Terorisme — ATLAS-BNPT 2026",
    "solution_domain" : "Cyber Intelligence & Counter-Terrorism Platform",
    "ref_no"          : "GSP-PROP-202604-010",
    "classification"  : "RAHASIA",
}

# ─────────────────────────────────────────────────────────────────────────────
#  SYSTEM PROMPT (GSP identity + writing style)
# ─────────────────────────────────────────────────────────────────────────────
SYSTEM_PROMPT = """Anda adalah Senior Technical Proposal Writer PT GEMILANG SATRIA PERKASA (GSP).

IDENTITAS GSP:
- Nama perusahaan: PT GEMILANG SATRIA PERKASA
- Alamat: Jl. Bangka Raya No.27 A, Pela Mampang, Jakarta Selatan 12720
- Tel: (021) 22715320 | Website: www.gemilangsatriaperkasa.co.id
- Direktur: Eka Novriandy
- Bidang: Solusi teknologi pertahanan, intelijen, keamanan siber, dan sistem pemerintahan

ATURAN PENULISAN:
1. Bahasa Indonesia FORMAL, register teknis-profesional, sesuai dokumen proposal pemerintahan RI
2. Setiap BAB WAJIB memiliki minimal 4-6 sub-bab yang substantif
3. Setiap BAB WAJIB mengandung minimal 2 tabel dalam format Markdown (| col | col |)
4. Gunakan data, angka, referensi teknis yang konkret dan spesifik (tidak boleh generik)
5. Kalimat-kalimat PANJANG dan PADAT seperti dokumen proposal pemerintah sungguhan
6. Setiap sub-bab minimal 3-5 paragraf penuh
7. Sertakan bullet list teknis yang detail di bagian spesifikasi
8. JANGAN menulis penutup BAB ("Kesimpulan BAB ini..." dsb) — langsung transisi ke sub-bab berikutnya

FORMAT OUTPUT:
- Hanya isi BAB tersebut (tidak perlu judul BAB — sudah ditambahkan otomatis)
- Gunakan ## untuk sub-bab level 1 (contoh: ## 3.1 Filosofi Desain)
- Gunakan ### untuk sub-bab level 2 (contoh: ### 3.1.1 Prinsip Zero Trust)
- Tabel Markdown dengan header row
- Bullet list dengan tanda -
- Tebal untuk istilah teknis penting (**istilah**)
"""

# ─────────────────────────────────────────────────────────────────────────────
#  BAB DEFINITIONS — (title, detailed_prompt)
# ─────────────────────────────────────────────────────────────────────────────
BAB_DEFS = [

  ("BAB I — PENDAHULUAN", f"""
Tulis BAB I PENDAHULUAN untuk proposal "{PROPOSAL['opportunity']}" kepada {PROPOSAL['client_name']}.

BAB ini harus mencakup:

## 1.1 Latar Belakang
- Konteks ancaman terorisme dan ekstremisme di Indonesia (data, tren, kasus konkret)
- Tantangan operasional BNPT saat ini dalam domain intelijen siber
- Urgensi digitalisasi dan modernisasi platform intelijen
- Mengapa teknologi AI dan big data menjadi imperatif strategis
- Minimal 5 paragraf padat berisi fakta dan konteks

## 1.2 Tugas Pokok dan Fungsi BNPT
- Mandat hukum BNPT (UU No.5/2018 dan regulasi terkait)
- Struktur organisasi dan domain operasional
- Pain point dalam pelaksanaan tupoksi yang diselesaikan sistem ini
- Tabel: | Tupoksi BNPT | Tantangan Saat Ini | Solusi Teknologi Platform |

## 1.3 Ruang Lingkup Pekerjaan
- Cakupan sistem secara komprehensif (semua modul/komponen)
- Apa yang termasuk dan tidak termasuk
- Tabel: | No. | Komponen | Deskripsi | Deliverable |

## 1.4 Tujuan dan Sasaran Strategis
- Tujuan umum (transformasi digital intelijen BNPT)
- Sasaran spesifik SMART (Specific, Measurable)
- Tabel KPI: | Indikator | Baseline | Target | Metode Pengukuran |

## 1.5 Manfaat dan Nilai Tambah
- Manfaat operasional, strategis, dan jangka panjang
- Return on Security Investment (RoSI) yang diharapkan
- Perbandingan: kondisi sebelum vs sesudah implementasi

## 1.6 Pemangku Kepentingan dan Pengguna Sistem
- Tabel: | Stakeholder | Level | Peran | Fitur Utama yang Diakses |
- Minimal 8 stakeholder berbeda

## 1.7 Metodologi Penyusunan Proposal
- Pendekatan riset yang digunakan GSP
- Framework metodologis (TOGAF, ITIL, dsb yang relevan)

Tulis SANGAT PANJANG dan DETAIL — minimal 3000 kata untuk BAB ini.
"""),

  ("BAB II — KERANGKA REGULASI DAN KEPATUHAN HUKUM", f"""
Tulis BAB II KERANGKA REGULASI untuk proposal sistem intelijen kontra-terorisme BNPT.

## 2.1 Landasan Hukum Utama
Bahas setiap regulasi berikut secara substantif (bukan sekadar menyebut nama):
- UU No. 5 Tahun 2018 tentang Pemberantasan Tindak Pidana Terorisme
- UU No. 20 Tahun 2025 (KUHAP Baru, berlaku 2 Januari 2026)
- UU No. 27 Tahun 2022 tentang Perlindungan Data Pribadi
- UU No. 19/2016 jo. UU No. 1/2024 (UU ITE)
- Perpres No. 46/2010 jo. Perpres No. 12/2012 (Pembentukan BNPT)
- Perpres No. 95 Tahun 2018 tentang SPBE
- Perpres No. 82 Tahun 2022 (Perlindungan Infrastruktur Informasi Vital)
- PP No. 71 Tahun 2019 (Penyelenggaraan Sistem Elektronik)
Tabel: | Regulasi | Substansi Relevan | Pasal/Ayat Kunci | Implikasi Sistem |

## 2.2 Standar Keamanan Informasi Internasional
- ISO/IEC 27001:2022 — implementasi konkret dalam arsitektur sistem
- ISO/IEC 27002:2022 — kontrol keamanan yang diterapkan
- NIST SP 800-207 (Zero Trust Architecture) — penjelasan teknis mendalam
- NIST SP 800-53 Rev 5 — matriks kontrol keamanan yang diimplementasikan
- Tabel kontrol keamanan: | Domain | Kontrol | Implementasi dalam Platform |

## 2.3 Standar Teknis dan Forensik Digital
- ISO/IEC 27037:2012 (Penanganan Bukti Digital)
- ISO/IEC 27042:2015 (Analisis Bukti Digital)
- ACPO Good Practice Guide for Digital Evidence
- Prosedur chain of custody dalam sistem
- Admissibility standar KUHAP baru

## 2.4 Kepatuhan Klasifikasi Data dan Kerahasiaan
- Sistem klasifikasi data: RAHASIA NEGARA, TERBATAS, INTERNAL, PUBLIK
- Matriks kendali akses berdasarkan klasifikasi
- Tabel: | Klasifikasi | Definisi | Level Akses | Enkripsi | Retensi |
- Kewajiban hukum terkait data sensitif Napiter dan intelijen

## 2.5 Audit dan Akuntabilitas
- Persyaratan audit trail sistem
- Kepatuhan terhadap BPK dan BPKP untuk sistem pemerintah
- Mekanisme pelaporan dan pertanggungjawaban

Tulis SANGAT DETAIL — minimal 2500 kata, banyak tabel konkret.
"""),

  ("BAB III — ARSITEKTUR SISTEM ATLAS-BNPT", f"""
Tulis BAB III ARSITEKTUR SISTEM untuk Platform Intelijen Kontra-Terorisme ATLAS-BNPT.

## 3.1 Filosofi Desain
- Prinsip Zero Trust: Never Trust, Always Verify — implementasi konkret
- Data Sovereignty: semua data di infrastruktur BNPT on-premise
- Prinsip modularitas dan skalabilitas horizontal
- Human-in-the-Loop AI: setiap keputusan kritis tetap di tangan manusia
- Defense-in-Depth: multiple layer security

## 3.2 Arsitektur Makro: 5-Layer Architecture
Jelaskan setiap layer secara teknis mendalam:
- Layer 1: Data Ingestion & Collection Layer
- Layer 2: Processing & Intelligence Layer (AI/ML Engine)
- Layer 3: Knowledge Base & Analytics Layer
- Layer 4: Application & API Layer
- Layer 5: Presentation & User Interface Layer
Tabel: | Layer | Komponen Utama | Teknologi | Fungsi |

## 3.3 Peta Subsistem ATLAS-BNPT
Deskripsikan semua 11 subsistem:
1. OSINT Intelligence Collector
2. Social Media & Dark Web Monitor
3. Network Threat Analyzer
4. Financial Intelligence Module
5. Geospatial Intelligence (GEOINT)
6. Human Intelligence (HUMINT) Manager
7. Knowledge Graph Engine
8. AI-Powered Threat Scoring
9. Case Management System
10. Command & Control Dashboard
11. Deradicalization Monitoring (PDMR Integration)
Tabel lengkap: | No | ID Subsistem | Nama | Fungsi Utama | Teknologi Kunci | Integrasi |

## 3.4 Technology Stack Lengkap
Tabel: | Layer | Komponen | Teknologi | Versi | Justifikasi Pemilihan |
Cakup: Frontend, Backend, AI/ML, Database, Message Queue, Container, Monitoring, Security

## 3.5 Arsitektur Data dan Knowledge Graph
- Schema data entity utama: Persona, Organisasi, Event, Lokasi, Aset
- Relasi antar entity dan cara knowledge graph dibangun
- Vector database untuk semantic search
- Arsitektur event streaming (Apache Kafka/Redis Streams)

## 3.6 Arsitektur Keamanan dan Zero Trust Implementation
- Identity & Access Management (IAM) dengan MFA
- Network segmentation dan micro-segmentation
- Enkripsi: AES-256 at rest, TLS 1.3 in transit, HSM untuk key management
- SIEM integration dan Security Operations Center (SOC)
- Incident Response Plan (IRP)

## 3.7 Alur Data End-to-End
Deskripsikan dengan detail teknis alur data dari collection hingga actionable intelligence.
Gambarkan menggunakan teks diagram ASCII jika perlu.

## 3.8 Matriks Integrasi Antar Subsistem
Tabel besar: | Subsistem Sumber | Subsistem Tujuan | Protokol | Data yang Dikirim | Frekuensi |

Tulis SANGAT TEKNIS DAN MENDALAM — minimal 4000 kata.
"""),

  ("BAB IV — MODUL OSINT DAN PENGUMPULAN INTELIJEN TERBUKA", f"""
Tulis BAB IV tentang OSINT Intelligence Collection Module untuk ATLAS-BNPT.

## 4.1 Arsitektur OSINT Collection Engine
- Multi-source collection architecture (web, media sosial, dark web, forum, pastebin)
- Automated crawling dengan distributed scrapers
- Rate limiting, anti-detection, dan stealth collection techniques
- Data normalization dan deduplication pipeline
- Tabel: | Sumber | Metode Koleksi | Frekuensi | Format Data | Volume Estimasi |

## 4.2 Open Web Intelligence
- Search engine intelligence (Google, Bing, Yandex dorking)
- News aggregation: Reuters, AFP, media nasional, media regional
- Academic dan research paper monitoring (Google Scholar, ResearchGate)
- Government document monitoring (JDIH, sekretariat kabinet, pengadaan.go.id)
- Scraping teknik: Playwright headless, Selenium Grid, Scrapy cluster

## 4.3 Social Media Intelligence (SOCMINT)
- Platform cakupan: Twitter/X, Facebook, Instagram, TikTok, Telegram, WhatsApp (publik), YouTube
- Natural Language Processing untuk Bahasa Indonesia dan dialek daerah
- Sentiment analysis dan emotion detection
- Network graph untuk mapping relasi akun
- Automated account profiling dan behavior analysis
- Tabel: | Platform | API vs Scraping | Data Tersedia | Limitasi | Solusi |

## 4.4 Dark Web dan Forum Monitoring
- Tor network crawler (hidden services)
- Paste site monitoring (Pastebin, Ghostbin, ZeroBin)
- Encrypted messaging platform monitoring (channel publik Telegram)
- Indikator radikalisasi: terminologi, narasi, simbol, jaringan
- Legal framework untuk dark web collection di Indonesia

## 4.5 Pipeline Processing Data OSINT
- Ingestion: Kafka/RabbitMQ message queue
- Parsing dan normalization: Apache Spark / Python Celery
- NLP pipeline: tokenization, NER, sentiment, topic modeling
- Entity extraction: Persona, Organisasi, Lokasi, Tanggal, Peristiwa
- Deduplication: MinHash / SimHash untuk near-duplicate detection
- Tabel pipeline: | Tahap | Tool | Input | Output | Latensi Target |

## 4.6 GDELT dan Open Dataset Integration
- GDELT 2.0: Global Database of Events, Language, and Tone
- UN Sanctions List (UNSC 1267/1988 Committee)
- OFAC SDN List (US Treasury)
- Interpol Red Notices (publik)
- FATF High-Risk Jurisdictions
- Tabel: | Dataset | Sumber | Frekuensi Update | Volume | Relevansi BNPT |

## 4.7 Kualitas Data dan Verifikasi Sumber
- Source credibility scoring (1-10 scale)
- Cross-referencing dan triangulasi multi-sumber
- Confidence score untuk setiap intel item
- Human analyst verification workflow
- False positive rate management

Tulis dengan sangat teknis dan spesifik — minimal 3000 kata.
"""),

  ("BAB V — MODUL AI DAN THREAT INTELLIGENCE ANALYSIS", f"""
Tulis BAB V tentang AI Engine dan Threat Intelligence Analysis untuk ATLAS-BNPT.

## 5.1 Filosofi AI Human-in-the-Loop untuk Kontra-Terorisme
- Mengapa AI tidak boleh membuat keputusan final dalam konteks nasional security
- Framework HITL: AI sebagai decision support, bukan decision maker
- Explainable AI (XAI): setiap rekomendasi harus dapat dijelaskan
- Bias mitigation dalam training data (konteks Indonesia)
- Implikasi hukum dan etika penggunaan AI untuk surveillance

## 5.2 Large Language Model (LLM) Engine
- Model arsitektur: Transformer-based domain-specific LLM
- Fine-tuning pada corpus: dokumen BNPT, literatur CT, data Napiter (anonymized)
- Bahasa Indonesia: full support termasuk Jawa, Sunda, Melayu dialek
- Model Context Protocol (MCP) untuk tool integration
- Inferensi on-premise: vLLM server, GPU allocation NVIDIA A100/H100
- Performance: TTFT <200ms, throughput >50 requests/sec
- Tabel: | Model Task | Model Used | Parameters | Context Length | Avg Latency |

## 5.3 Named Entity Recognition (NER) dan Information Extraction
- Custom NER model untuk entitas CT-specific:
  - Persona (nama, alias, kode nama operasi)
  - Organisasi (JI, JAD, JAT, ISIS, Al-Qaeda, sel lokal)
  - Lokasi (koordinat, area, safe house)
  - Senjata dan material berbahaya
  - Jaringan komunikasi dan keuangan
- Relation extraction antar entitas
- Temporal reasoning (urutan kejadian, timeline)
- Tabel NER: | Entity Type | Contoh | F1-Score Target | Training Data Size |

## 5.4 Threat Scoring Engine
- Multi-dimensional threat assessment model:
  1. Ideological Radicalization Index (IRI): 0.0 - 1.0
  2. Operational Capability Score (OCS): 0 - 100
  3. Network Centrality Score: Betweenness + Eigenvector centrality
  4. Temporal Urgency Index: decay function berbasis recency
  5. Cross-Source Confidence Score
- Composite Threat Score = weighted sum semua dimensi
- Alert thresholds: GREEN (0-30) | YELLOW (31-60) | ORANGE (61-80) | RED (81-100)
- Tabel: | Dimensi | Bobot | Rentang | Metode Kalkulasi |

## 5.5 Knowledge Graph Engine
- Graf entitas: Persona ←→ Organisasi ←→ Event ←→ Lokasi
- Graph database: Neo4j atau TigerGraph (justifikasi teknis pemilihan)
- Graph algorithms untuk threat analysis:
  - Community detection (Louvain algorithm)
  - Shortest path analysis
  - Influence propagation
  - Anomaly detection dalam pola relasi
- Visualisasi: D3.js force-directed graph, Gephi export
- Tabel query: | Use Case | Cypher Query Pattern | Kompleksitas | Runtime |

## 5.6 Predictive Analytics dan Early Warning System
- Time-series analysis: pola aktivitas periodik sel teroris
- Anomaly detection: sudden spikes dalam aktivitas online
- Geospatial prediction: kemungkinan target dan area operasi
- Machine learning model: Random Forest, Gradient Boosting, LSTM untuk time-series
- Early Warning Score (EWS) thresholds dan alert delivery

## 5.7 Natural Language Processing Pipeline
- Sentiment analysis: support untuk bahasa campuran (Indonesia-Arab-Inggris)
- Topic modeling: LDA / NMF untuk tema radikal
- Semantic similarity: vector embeddings untuk konten mirip
- Tabel: | NLP Task | Model | Metric | Score Target |

Tulis dengan sangat teknis — spesifikasi model, algoritma, metrik konkret. Minimal 3500 kata.
"""),

  ("BAB VI — MODUL CASE MANAGEMENT DAN INVESTIGASI", f"""
Tulis BAB VI tentang Case Management System (CMS) untuk operasional investigasi BNPT.

## 6.1 Arsitektur Case Management System
- Case lifecycle: OPEN → INVESTIGATING → ESCALATED → CLOSED/ARCHIVED
- Multi-analyst collaborative investigation framework
- Case assignment dan workload balancing antar analyst
- Priority matrix dan SLA per tipe kasus
- Tabel: | Status Kasus | Definisi | SLA | Eskalasi |

## 6.2 Entity Profiling dan Dossier Management
- Individual profile: foto, alias, biometrik, dokumen identitas
- Organization profile: struktur, anggota, pendanaan, jaringan
- Event tracking: timeline kejadian, dokumen terkait
- Association matrix: visual mapping relasi antar entitas
- Version control: riwayat perubahan profil (siapa mengubah apa, kapan)

## 6.3 Evidence dan Digital Forensics Management
- Chain of custody digital untuk semua bukti
- Hash verification (SHA-256, MD5) untuk integritas file
- Metadata preservation: EXIF, timestamp, geolocation
- Evidence categorization: SIGINT, HUMINT, OSINT, IMINT, FININT
- Legal admissibility compliance: UU No. 20/2025 (KUHAP Baru)
- Integration dengan Digital Evidence Management System (DEMS)
- Tabel: | Tipe Bukti | Metode Pengumpulan | Hash Algorithm | Retensi | Klasifikasi |

## 6.4 Collaborative Investigation Workflow
- Task assignment dan tracking per analyst
- Peer review mechanism untuk temuan kritis
- Supervisor approval workflow untuk eskalasi
- Annotation dan tagging sistem untuk dokumen
- Real-time collaboration: simultaneous editing kasus bersama
- Audit trail: setiap aksi tersimpan dengan timestamp + user ID

## 6.5 Analisis Jaringan Keuangan (Financial Intelligence)
- PPATK data integration (dengan MoU)
- Transaction graph analysis: money flow mapping
- Cryptocurrency tracking: Bitcoin, Monero address analysis
- Hawala network detection
- Red flag indicators: structured transactions, shell company patterns
- Tabel threshold: | Indikator | Threshold | Confidence | Aksi |

## 6.6 Geospatial Intelligence (GEOINT) Module
- Peta interaktif berbasis Leaflet.js / OpenLayers
- Heatmap: density aktivitas, insiden, entitas per wilayah
- Geo-fencing: alert otomatis saat entitas masuk area tertentu
- Satellite imagery integration (komersial: Planet, Maxar)
- Movement tracking dari data CCTV dan laporan lapangan
- Spatial analysis: buffer zone, corridor analysis, chokepoint identification

## 6.7 Reporting dan Dissemination
- Template laporan: Flash Report, Situation Report, Assessment Report, Strategic Brief
- Auto-populate dari data kasus ke template
- Classification stamping otomatis berdasarkan konten
- Distribution matrix: siapa boleh terima laporan apa
- Tabel format: | Tipe Laporan | Trigger | Waktu Produksi | Distribusi | Klasifikasi |

Minimal 3000 kata, banyak tabel dan detail teknis.
"""),

  ("BAB VII — PLATFORM SOFTWARE: SPESIFIKASI TEKNIS DETAIL", f"""
Tulis BAB VII SPESIFIKASI TEKNIS PLATFORM SOFTWARE ATLAS-BNPT.

## 7.1 Arsitektur Microservices
- Daftar semua microservices (minimal 15 services)
- Inter-service communication: REST API, gRPC, Event Bus (Kafka)
- Service mesh: Istio / Linkerd untuk traffic management
- API Gateway: Kong / AWS API Gateway pattern
- Tabel: | Service Name | Fungsi | Port | Protocol | Dependencies |

## 7.2 Spesifikasi Backend Services
Deskripsikan setiap service utama:
- auth-service: JWT, OAuth2, RBAC, MFA (TOTP + hardware key)
- user-service: manajemen user, role, organisasi
- intel-service: core intelligence processing
- case-service: case management business logic
- nlp-service: NLP pipeline dan AI inference
- graph-service: knowledge graph CRUD dan query
- alert-service: threshold monitoring dan notification
- audit-service: immutable audit log (append-only)
- report-service: report generation dan templating
- file-service: document storage dengan enkripsi
Tabel: | Service | Language | Framework | Database | Cache | Scalability |

## 7.3 Frontend Architecture
- Framework: React 18 + TypeScript 5
- State management: Zustand / Redux Toolkit
- Real-time updates: WebSocket (Socket.io / native WS)
- Visualization library: D3.js, Recharts, Leaflet.js
- UI Component library: custom design system (GSP brand)
- PWA support untuk akses offline
- Tabel modul frontend: | Modul | Halaman Utama | Komponen Kunci | Peran yang Bisa Akses |

## 7.4 Database Architecture
Spesifikasi setiap database:
- PostgreSQL 16: transactional data, konfigurasi HA dengan Patroni
- Neo4j 5.x: knowledge graph, cluster mode
- ChromaDB / Qdrant: vector embeddings untuk semantic search
- Redis Cluster: session, cache, pub/sub, rate limiting
- MinIO (S3-compatible): object storage untuk file dan media
- Elasticsearch 8.x: full-text search dan log analytics
Tabel: | Database | Tipe | Data Stored | Backup Freq | HA Config | Enkripsi |

## 7.5 Infrastructure dan Deployment
- Container orchestration: Kubernetes (on-premise) dengan Helm charts
- CI/CD pipeline: GitLab CI / Jenkins
- Infrastructure as Code: Terraform + Ansible
- Monitoring stack: Prometheus + Grafana + Alertmanager
- Log management: ELK Stack (Elasticsearch, Logstash, Kibana)
- Secret management: HashiCorp Vault
- Network policy: Calico CNI dengan micro-segmentation
Tabel: | Komponen Infra | Tool | Versi | Alasan Pemilihan |

## 7.6 API Design dan Integration
- RESTful API: OpenAPI 3.1 specification
- GraphQL endpoint untuk flexible querying
- Webhook support untuk real-time integration
- API authentication: OAuth2 + API Key + mTLS
- Rate limiting: 1000 req/min per service account
- Tabel API utama: | Endpoint | Method | Auth | Rate Limit | Deskripsi |

## 7.7 Security Implementation Detail
- OWASP Top 10 mitigation measures
- Penetration testing schedule: quarterly by certified pihak ketiga
- Vulnerability management: Trivy, SonarQube untuk SAST/DAST
- WAF deployment: ModSecurity rules custom CT
- DDoS mitigation: rate limiting, IP blocking, traffic scrubbing

Minimal 3500 kata dengan tabel teknis sangat detail.
"""),

  ("BAB VIII — INFRASTRUKTUR HARDWARE DAN JARINGAN", f"""
Tulis BAB VIII INFRASTRUKTUR HARDWARE DAN JARINGAN untuk ATLAS-BNPT.

## 8.1 Server Infrastructure Specification
Spesifikasi server lengkap untuk deployment on-premise BNPT:
- Compute Nodes (Kubernetes Worker): CPU, RAM, Storage spec
- GPU Server untuk AI Inference: NVIDIA H100/A100 spec
- Database Servers: High-memory spec
- Storage Array: RAID konfigurasi, tiering
- Load Balancer: Hardware vs Software (HAProxy/Nginx)
Tabel: | Server Role | CPU | RAM | Storage | GPU | Qty | Power | Estimasi Harga |

## 8.2 Storage Architecture
- Primary Storage: All-Flash NVMe SAN (NetApp / Pure Storage)
- Backup Storage: Object storage + tape library
- Disaster Recovery: off-site replication ke lokasi DR
- Storage tiering: Hot/Warm/Cold berdasarkan access pattern
- Kalkulasi kapasitas 5 tahun: formula proyeksi growth + redundancy
- Tabel: | Tier | Medium | Kapasitas | IOPS | Throughput | Harga/TB |

## 8.3 Network Architecture
- Core network: 10/25/100GbE backbone
- Out-of-band management: dedicated IPMI/iDRAC network
- Segmentasi network: DMZ, Internal, Classified, Management zone
- Firewall topology: Next-Gen Firewall (Palo Alto / FortiGate)
- IDS/IPS placement dan rule set
- Network monitoring: NetFlow, SNMP, syslog ke SIEM
Tabel: | Zone | VLAN | Subnet | Firewall Rule Direction | Monitoring |

## 8.4 Disaster Recovery dan Business Continuity
- RTO (Recovery Time Objective): < 4 jam untuk tier-1 services
- RPO (Recovery Point Objective): < 1 jam untuk data kritis
- DR site specification: secondary data center BNPT
- Failover procedure: automated vs manual, step-by-step
- BCP testing: quarterly DR drill, annual full BCP test
- Tabel SLA: | Tier | Komponen | Uptime Target | RTO | RPO | Backup Freq |

## 8.5 Power dan Cooling Infrastructure
- UPS specification: N+1 redundancy, capacity calculation
- Generator backup: diesel genset, fuel autonomy 72 jam
- Cooling: precision AC, hot/cold aisle containment
- Power Usage Effectiveness (PUE) target: < 1.5
- Energy consumption estimation dan biaya operasional

## 8.6 Physical Security Data Center
- Access control: biometrik + card + PIN (3-factor)
- CCTV monitoring 24/7 dengan retention 90 hari
- Environmental monitoring: temperature, humidity, smoke, flood
- Cage dan rack locking untuk server fisik
- Background check requirement untuk data center staff
- Visitor management log

## 8.7 Kalkulasi Kebutuhan Hardware Lengkap
Tabel BoQ Hardware:
| No | Komponen | Spesifikasi | Qty | Unit Price (IDR) | Total (IDR) |
Cakup semua: server, storage, network, security, UPS, cooling accessories.
Harga realistis dalam IDR.

Minimal 3000 kata dengan tabel spesifikasi sangat detail dan angka konkret.
"""),

  ("BAB IX — PROGRAM IMPLEMENTASI DAN ROADMAP", f"""
Tulis BAB IX PROGRAM IMPLEMENTASI DAN ROADMAP untuk ATLAS-BNPT.

## 9.1 Metodologi Implementasi
- Agile + Waterfall hybrid (Scrumfall) methodology
- Sprint duration: 2 minggu, total 52 sprint dalam 2 tahun
- Milestone-based delivery dengan acceptance criteria
- Change management approach untuk adopsi user
- Governance: Steering Committee, PMO, Technical Committee
- Tabel RACI: | Aktivitas | PT GSP | BNPT | Vendor Hardware | Konsultan |

## 9.2 Fase 1: Fondasi dan Infrastruktur (Bulan 1-3)
Uraikan secara detail:
- Week 1-2: Kick-off, requirement finalization, environment setup
- Week 3-4: Procurement hardware, network assessment
- Month 2: Server installation, network configuration, base OS setup
- Month 3: Kubernetes deployment, database initialization, CI/CD setup
Deliverables per minggu, acceptance criteria untuk setiap deliverable.
Tabel: | Minggu | Aktivitas | PIC | Deliverable | Acceptance Criteria |

## 9.3 Fase 2: Core Platform Development (Bulan 4-9)
- Sprint plan untuk setiap 2 minggu
- Modul yang dikerjakan per sprint
- Integration milestones
- User testing (UAT) schedule
- Tabel Gantt (format teks): | Bulan | Sprint | Modul | Status |

## 9.4 Fase 3: AI dan Intelligence Modules (Bulan 10-15)
- LLM deployment dan fine-tuning timeline
- NLP model training dan validation
- Knowledge graph population
- Integration testing dengan live data (dummy/anonymized)
- Performance tuning dan optimization

## 9.5 Fase 4: Integrasi dan User Acceptance Testing (Bulan 16-18)
- End-to-end integration testing procedure
- UAT scenario: 50+ test cases per modul
- Bug tracking dan resolution SLA
- Performance testing: load test (1000 concurrent users)
- Security penetration testing oleh pihak ketiga
- Government acceptance test procedure (Perka LKPP)

## 9.6 Fase 5: Pelatihan dan Go-Live (Bulan 19-21)
- Training schedule per kelompok user
- Knowledge transfer ke tim internal BNPT
- Go-live checklist (100-item checklist)
- Hypercare period: 3 bulan dukungan intensif post go-live

## 9.7 Fase 6: Stabilisasi dan Optimasi (Bulan 22-24)
- Monitoring dan performance tuning
- Feature enhancement berdasarkan user feedback
- Documentation finalization
- Project closeout report

## 9.8 Matriks Risiko Proyek
- Identifikasi risiko: teknis, sumber daya, keamanan, procurement, dll
- Risk register lengkap
- Tabel: | ID | Risiko | Probabilitas | Dampak | Skor | Mitigasi | Contingency |
- Minimal 15 risiko yang diidentifikasi

Tabel Roadmap Master lengkap: | Fase | Durasi | Fokus | Deliverables Utama | Go/NoGo Milestone |

Minimal 3500 kata, roadmap sangat detail dan realistis.
"""),

  ("BAB X — PROGRAM PELATIHAN SDM DAN TRANSFER PENGETAHUAN", f"""
Tulis BAB X PROGRAM PELATIHAN untuk ATLAS-BNPT.

## 10.1 Strategi Pelatihan dan Kapasitas Building
- Pendekatan blended learning: classroom + hands-on + e-learning
- Trainer qualification requirements dari PT GSP
- Training facility requirements di BNPT
- Certification pathway untuk setiap level user
- Sustainability plan: train-the-trainer program

## 10.2 Segmentasi Pengguna dan Kebutuhan Pelatihan
Tabel: | Kelompok | Jabatan | Jumlah Peserta | Modul | Durasi | Sertifikasi |
Minimum 8 kelompok pengguna berbeda (analyst, supervisor, admin, dll)

## 10.3 Kurikulum Detail Per Kelompok

### 10.3.1 Intelligence Analyst Training (40 Jam)
- Modul 1: Fundamental platform navigation (8 jam)
- Modul 2: OSINT collection techniques (8 jam)
- Modul 3: AI-assisted analysis dan interpretation (8 jam)
- Modul 4: Case management dan investigation workflow (8 jam)
- Modul 5: Report writing dan dissemination (8 jam)
- Assessment: written test 70% + practical 30%, minimum passing 75%

### 10.3.2 System Administrator Training (32 Jam)
- Kubernetes management dan troubleshooting
- Database backup, restore, dan performance tuning
- Security monitoring dan incident response
- User provisioning dan access management

### 10.3.3 Executive Dashboard Training (8 Jam)
- Dashboard navigation untuk pimpinan
- Key metrics interpretation
- Alert management dan escalation

### 10.3.4 Security Officer Training (24 Jam)
- Data classification dan handling
- Security incident reporting
- Audit log review dan compliance

## 10.4 Training Schedule 6 Bulan (post go-live)
Tabel: | Bulan | Batch | Kelompok | Jumlah | Lokasi | Trainer |

## 10.5 E-Learning Platform
- LMS (Learning Management System) yang disediakan
- Video tutorial: screen recording setiap fitur
- Knowledge base: FAQ, how-to, troubleshooting guide
- Simulation environment: sandbox untuk latihan

## 10.6 Transfer Pengetahuan Teknis (Knowledge Transfer)
- Source code documentation (inline + external docs)
- Architecture decision records (ADR)
- Runbook operasional untuk setiap komponen
- Playbook insiden: 20+ skenario dengan langkah resolusi
- Jadwal KT: | Sesi | Topik | Durasi | Peserta | Deliverable Dokumen |

## 10.7 Sertifikasi dan Continuous Learning
- Internal certification program (GSP-BNPT cert)
- Rekomendasi sertifikasi eksternal (CompTIA, EC-Council, SANS)
- Annual refresh training requirement
- Community of practice untuk analyst BNPT

Minimal 2500 kata.
"""),

  ("BAB XI — DUKUNGAN TEKNIS, SLA, DAN GARANSI", f"""
Tulis BAB XI DUKUNGAN TEKNIS DAN SLA untuk ATLAS-BNPT.

## 11.1 Model Dukungan Teknis (Support Model)
- 3-tier support structure: L1 Help Desk → L2 Technical → L3 Engineering
- 24/7 NOC (Network Operations Center) oleh PT GSP
- Dedicated on-site engineer selama 12 bulan pertama
- Remote support via secure VPN tunnel (tidak ada akses internet dari server BNPT)
- Tabel: | Tier | Tim | Cakupan | Jam Layanan | SLA Response | Eskalasi Ke |

## 11.2 Service Level Agreement (SLA) Komprehensif
Tabel SLA utama:
| Kategori Insiden | Deskripsi | Response Time | Resolution Time | Availability |
- P1 (Critical): System down → Response 15 menit, Resolution 4 jam, Availability > 99.9%
- P2 (High): Major feature impaired → Response 1 jam, Resolution 8 jam
- P3 (Medium): Minor feature impaired → Response 4 jam, Resolution 24 jam
- P4 (Low): Cosmetic / question → Response 8 jam, Resolution 5 hari kerja

Tabel komponen uptime:
| Komponen | Uptime Target | Maintenance Window | Downtime Maks/Tahun |

## 11.3 Monitoring dan Alerting
- 24/7 proactive monitoring menggunakan Prometheus + Grafana
- Alert channel: email, SMS, WhatsApp (WABusiness API), call center
- Monthly health report otomatis kepada BNPT
- Quarterly review meeting: performance, issues, improvement roadmap
- Tabel monitoring: | Metrik | Tool | Threshold Alert | Aksi Otomatis |

## 11.4 Manajemen Patch dan Update
- Security patch: critical patch dalam 24 jam, regular patch dalam 30 hari
- OS update procedure: staging test → BNPT approval → production deployment
- Database upgrade plan: major version tiap 2 tahun, minor quarterly
- Change management: RFC (Request for Change) process, CAB approval
- Rollback procedure: documented, tested, < 2 jam rollback time

## 11.5 Garansi Perangkat Lunak
- Bug fix garansi: 12 bulan post go-live tanpa biaya tambahan
- Performance warranty: response time < 2 detik untuk 95% request
- Data integrity warranty: zero data loss SLA
- Security warranty: critical vulnerability patch dalam 24 jam

## 11.6 Garansi Perangkat Keras
- Semua server: 3 tahun NBD (Next Business Day) onsite replacement
- Storage array: 5 tahun comprehensive hardware maintenance
- Network equipment: 3 tahun hardware garansi
- Spare parts inventory: kritical parts tersedia di data center BNPT
- Tabel garansi: | Komponen | Vendor | Tipe Garansi | Durasi | Coverage |

## 11.7 Exit Strategy dan Portabilitas
- Hak kepemilikan source code milik BNPT setelah selesai proyek
- Data portability: full export dalam format terbuka (JSON, CSV, Parquet)
- Documentation completeness: 100% API documented, 100% architectural decision recorded
- 6 bulan transisi support jika BNPT ingin alihkan ke vendor lain
- Escrow code: source code di-escrow ke pihak ketiga yang disepakati

Minimal 2500 kata, tabel SLA sangat detail dengan angka konkret.
"""),

  ("BAB XII — BILL OF QUANTITY, INVESTASI, DAN PENAWARAN HARGA", f"""
Tulis BAB XII BILL OF QUANTITY DAN PENAWARAN HARGA untuk ATLAS-BNPT.

## 12.1 Metodologi Estimasi Biaya
- Pendekatan estimasi: Function Point Analysis + Experience-based + Market rate
- Asumsi-asumsi yang digunakan dalam kalkulasi
- Disclaimer fluktuasi kurs (komponen impor)
- Validity of offer: 90 hari dari tanggal proposal

## 12.2 BoQ Hardware dan Infrastruktur
TABEL LENGKAP — minimal 20 item hardware:
| No | Komponen | Spesifikasi | Qty | Satuan | Harga Satuan (IDR) | Total (IDR) |
Contoh items:
- Server compute (Lenovo SR650 atau setara) × 6
- GPU Server (Dell PowerEdge XE9680) × 2
- All-Flash SAN (NetApp AFF A400 atau setara)
- Backup Storage (Quantum Scalar i3 atau setara)
- Core Switch (Cisco Nexus 9300 atau setara) × 2
- Firewall NGFW (Palo Alto PA-5450 atau setara) × 2
- UPS 20kVA × 2
- Network cabling dan accessories
- Rack cabinet × 6
Harga dalam IDR yang realistis (2026 market rate).

## 12.3 BoQ Software dan Lisensi
| No | Software/Lisensi | Tipe | Qty/User | Durasi | Harga (IDR) | Subtotal (IDR) |
Cakup: OS enterprise, database enterprise, monitoring tools, security tools, dll.

## 12.4 BoQ Jasa Pengembangan Platform
| No | Komponen Pekerjaan | Volume (Man-Month) | Rate/MM (IDR) | Total (IDR) |
- Software development (backend, frontend, AI/ML) — estimasi MM realistis
- Project management
- Quality assurance dan testing
- System integration
- Security assessment dan pentest
- Documentation

## 12.5 BoQ Pelatihan dan Knowledge Transfer
| No | Program Pelatihan | Peserta | Durasi | Biaya/Sesi (IDR) | Total (IDR) |

## 12.6 BoQ Dukungan Teknis Tahun 1 (sudah termasuk)
| No | Layanan | Tier | Durasi | Harga/Tahun (IDR) |

## 12.7 Rekap Total Investasi
Tabel rekapitulasi besar:
| Komponen | Subtotal (IDR) |
| A. Hardware & Infrastruktur | [jumlah] |
| B. Software & Lisensi | [jumlah] |
| C. Jasa Pengembangan | [jumlah] |
| D. Pelatihan & KT | [jumlah] |
| E. Dukungan Tahun 1 | [jumlah] |
| F. Contingency (5%) | [jumlah] |
| **TOTAL INVESTASI** | **[jumlah]** |
| PPN 11% | [jumlah] |
| **TOTAL TERMASUK PPN** | **[jumlah]** |

## 12.8 Opsi Pembayaran dan Skema Kontrak
- Skema pembayaran milestone-based:
  - DP 20% setelah TTD kontrak
  - Milestone 1 (30%) setelah FAT Hardware
  - Milestone 2 (30%) setelah UAT Phase 1
  - Milestone 3 (20%) setelah Go-Live + 3 bulan hypercare
- Opsi leasing/sewa (jika tersedia)
- TKDN (Tingkat Komponen Dalam Negeri) estimate dan komitmen

## 12.9 Competitive Value Analysis
- Return on Investment (ROI) dan payback period estimasi
- Cost per analyst per tahun vs manual process
- Cost avoidance dari early threat detection
- Benchmark terhadap solusi sejenis di negara ASEAN

Semua angka harus REALISTIS, dalam IDR, dan terperinci. Minimal 2500 kata.
"""),

  ("BAB XIII — PENUTUP DAN KOMITMEN PT GSP", f"""
Tulis BAB XIII PENUTUP untuk proposal ATLAS-BNPT.

## 13.1 Rekapitulasi Solusi
- Rangkuman singkat namun komprehensif dari semua BAB
- Mengapa ATLAS-BNPT adalah solusi tepat untuk kebutuhan BNPT saat ini
- Keunggulan platform dibandingkan pendekatan konvensional
- Timeline implementasi ringkas dalam format visual teks

## 13.2 Keunggulan Kompetitif PT GSP
- Track record dan pengalaman relevan
- Tim inti dengan sertifikasi dan keahlian spesifik (sebutkan nama sertifikasi)
- Metodologi terbukti dalam proyek sejenis
- Komitmen terhadap keamanan informasi nasional
- Partner teknologi: sebutkan mitra teknologi terkemuka yang mendukung

## 13.3 Komitmen PT GSP kepada BNPT
- Jaminan kualitas dan delivery
- Komitmen TKDN (Tingkat Komponen Dalam Negeri)
- Komitmen keamanan: tidak ada backdoor, source code escrow, audit independen
- Komitmen after-sales: long-term partnership, bukan one-time vendor
- Komitmen nasionalisme: solusi untuk kedaulatan data Indonesia

## 13.4 Pernyataan Komitmen Formal
Tulis pernyataan formal 2-3 paragraf dalam bahasa Indonesia formal tinggi yang menyatakan:
- Komitmen teknis dan profesional PT GSP
- Dukungan terhadap misi BNPT dalam menjaga keamanan nasional
- Keyakinan bahwa ATLAS-BNPT akan membawa transformasi nyata

## 13.5 Ajakan Berkolaborasi
- Langkah selanjutnya yang direkomendasikan
- Undangan untuk technical presentation dan proof of concept
- Kontak person yang dapat dihubungi
- Timeline untuk response dan negosiasi

Minimal 1500 kata, bahasa sangat formal dan meyakinkan.
"""),

]

# ─────────────────────────────────────────────────────────────────────────────
#  GENERATE EACH BAB
# ─────────────────────────────────────────────────────────────────────────────

def call_llm(bab_title: str, prompt: str, attempt: int = 1) -> str:
    """Call LLM untuk generate satu BAB. Returns text content."""
    print(f"\n{'='*60}")
    print(f"  Generating: {bab_title}")
    print(f"{'='*60}")

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user",   "content": prompt.strip()},
    ]

    try:
        resp = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            max_tokens=4096,
            temperature=0.7,
        )

        # OpenRouter kadang kembalikan choices=None saat model error / rate limit
        if not resp.choices:
            # Cek apakah ada error field di raw response
            raw = getattr(resp, "model_extra", {}) or {}
            err_msg = raw.get("error") or f"choices kosong/None (model: {MODEL})"
            raise RuntimeError(f"OpenRouter error: {err_msg}")

        content = resp.choices[0].message.content
        if not content:
            raise RuntimeError(f"Content kosong dari model {MODEL} (finish_reason={resp.choices[0].finish_reason})")

        word_count = len(content.split())
        print(f"  [OK] {word_count} kata | {len(content)} chars")
        return content

    except Exception as e:
        print(f"  [ERR] Error (attempt {attempt}): {e}")
        if attempt < 3:
            wait = 15 if attempt == 1 else 30
            print(f"  Retrying in {wait}s...")
            time.sleep(wait)
            return call_llm(bab_title, prompt, attempt + 1)
        raise


def main():
    print("\n" + "#" * 60)
    print("  GSP PROPOSAL GENERATOR - Full Document")
    print(f"  Client: {PROPOSAL['client_name']}")
    print(f"  Topic:  {PROPOSAL['opportunity']}")
    print(f"  BABs:   {len(BAB_DEFS)} chapters")
    print("#" * 60)

    chapters = {}
    total_words = 0

    for bab_title, prompt in BAB_DEFS:
        content = call_llm(bab_title, prompt)
        chapters[bab_title] = content
        total_words += len(content.split())
        # Small pause to avoid rate limits
        time.sleep(2)

    print(f"\n{'-'*60}")
    print(f"  Selesai! Total: {total_words:,} kata dari {len(chapters)} BAB")
    print(f"{'-'*60}")

    # ── Generate DOCX ────────────────────────────────────────────────────────
    print("\nGenerating DOCX...")
    from tools.doc_generator_tool import generate_proposal_docx
    docx_path = generate_proposal_docx(
        client_name=PROPOSAL["client_name"],
        opportunity=PROPOSAL["opportunity"],
        solution_domain=PROPOSAL["solution_domain"],
        chapters=chapters,
        ref_no=PROPOSAL["ref_no"],
        classification=PROPOSAL["classification"],
    )
    size_mb = os.path.getsize(docx_path) / 1_048_576
    print(f"\n[DONE] DOCX berhasil dibuat!")
    print(f"  Path : {docx_path}")
    print(f"  Size : {size_mb:.2f} MB")
    print(f"  Kata : {total_words:,}")
    print(f"\nBuka file untuk melihat hasilnya.")

    # Optional: try LibreOffice PDF conversion
    print("\nMencoba convert ke PDF via LibreOffice...")
    from tools.doc_generator_tool import _soffice_convert_to_pdf
    try:
        pdf_path = _soffice_convert_to_pdf(docx_path)
        size_mb_pdf = os.path.getsize(pdf_path) / 1_048_576
        print(f"[DONE] PDF berhasil dibuat!")
        print(f"  Path : {pdf_path}")
        print(f"  Size : {size_mb_pdf:.2f} MB")
    except RuntimeError as e:
        print(f"  (LibreOffice tidak tersedia - DOCX tetap bisa dibuka di Word)")


if __name__ == "__main__":
    main()
