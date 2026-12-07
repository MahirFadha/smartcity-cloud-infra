# Portal Satu Pintu Smart City — High-Availability Cloud Infrastructure

Proyek simulasi arsitektur *cloud computing* berskala besar berbasis Docker Compose (**40 container *baseline* / 46 container *peak*** + 2 container *one-shot* `etcd-init` & `minio-init`) untuk studi kasus **API Gateway Portal Layanan Publik Smart City**. Dirancang dengan *single entry point* WAF, *high availability* berlapis, *rate limiting*, *circuit breaker*, *sharding* basis data dinamis, isolasi jaringan (*zero trust*), dan uji beban bertahap hingga **1.000 Virtual Users** (target SLA `P95 < 200 ms`, *error rate* `< 1%`).

---

## 1. Arsitektur Sistem

Sistem dibagi ke dalam **6 zona pertahanan dan pemrosesan** di atas **5 jaringan Docker terisolasi**:

```mermaid
flowchart LR
    Client["Client / Warga & k6"] -->|":80 / :443"| WAF["Nginx WAF\n(OWASP Filter & TLS)"]

    WAF -->|"SQLi / XSS / LFI"| HP["Honeypot Isolated\n(honeypot_net .10.10\nHTTP :8080 & SSH :2222)"]
    WAF -->|"Static & /bukti/*"| CDNE["cdn-edge\n(.20.40)"] --> CDNO["cdn-origin\n(.20.41 / .30.41)"] --> MLB["minio-lb\n(.30.30)"] --> MINIO["MinIO 4-Node EC:2\n(minio-1..4 .30.31-.34)"]

    WAF -->|"/api/*"| VIP["Keepalived VIP\n(.20.20 / VIP .20.25)"]
    VIP --> HA1["HAProxy-1 (.20.21)"]
    VIP -.->|"Backup"| HA2["HAProxy-2 (.20.22)"]
    HA1 & HA2 --> KONG["Kong Cluster (DB-less)\nkong-1 & kong-2 (.20.31/.32)\nRate Limit + Active/Passive CB"]

    KONG --> AUTH["auth-svc (:3001)\n2-4 pods"]
    KONG --> KEP["kep-svc (:3002)\n2-4 pods"]
    KONG --> PAJAK["pajak-svc (:3003)\n2-4 pods"]

    AUTH & KEP & PAJAK --> REDIS["Redis Sentinel HA\nmaster/replica/sentinel (.30.11-.13)"]
    PAJAK --> RMQ["RabbitMQ 3.13\n(.30.20 Async Queue)"]
    PAJAK -.->|"Put Bukti"| MLB
    AUTH & KEP & PAJAK --> ETCD["etcd v3.5.15 (.40.10)\n/smartcity/shard_map"]

    AUTH & KEP & PAJAK --> SH1["Shard 1 (LS 0-3)\npgbouncer-s1 -> pgpool-s1 -> pg-s1 primary/standby"]
    AUTH & KEP & PAJAK --> SH2["Shard 2 (LS 4-7)\npgbouncer-s2 -> pgpool-s2 -> pg-s2 primary/standby"]
    AUTH & KEP & PAJAK --> SH3["Shard 3 (LS 8-11)\npgbouncer-s3 -> pgpool-s3 -> pg-s3 primary/standby"]

    PROM["Prometheus (:9090)"] -->|"Scrape"| KONG & HA1 & HA2 & HP & AUTH & KEP & PAJAK & CADV["cAdvisor (.50.30)"]
    GRAF["Grafana (:3000)"] --> PROM
```

- **Diagram Arsitektur Lengkap:** [Dokumentasi/Diagram Arsitektur.png](Dokumentasi/Diagram%20Arsitektur.png)
- **Diagram Topologi Jaringan:** [docs_assets/diagram_topologi_jaringan.png](docs_assets/diagram_topologi_jaringan.png)

### Ringkasan Alur & Komponen Utama
1. **Perimeter Security & Edge (`waf`, `honeypot`):** `waf` menjadi satu-satunya pintu publik (`80/443`, TLS 1.2/1.3). Pola serangan OWASP (SQLi, XSS, LFI/`.env`, *malicious scanner*) dialihkan ke `honeypot` (`172.20.10.10`) di jaringan terisolasi tanpa rute ke *backend*.
2. **Dual-Edge CDN & Object Storage (`cdn-edge`, `cdn-origin`, `minio-lb`, `minio-1..4`):** Konten statis (`/`, `/demo.html`) dan dokumen bukti bayar (`/bukti/*.txt`) disajikan melalui 2 lapis cache Nginx dari klaster MinIO 4-node *Erasure Coding* `EC:2`.
3. **Ingress & API Gateway (`keepalived-vip`, `haproxy-1/2`, `kong-1/2`):** `keepalived-vip` meneruskan trafik `/api/*` ke pasangan HAProxy *Active-Backup* (`proxy_next_upstream error timeout` untuk mencegah *cascading failure*), lalu ke klaster Kong DB-less dengan *Rate Limiting* (`25 req/detik`, `300 req/menit` per node, *fail-open*) dan *Active/Passive Circuit Breaker*.
4. **Microservices Elastic (`auth-svc`, `kep-svc`, `pajak-svc`):** Layanan Node.js 20 tanpa `container_name` maupun IP statis agar mendukung `--scale` horizontal (2 pod *baseline* hingga 4 pod *peak* per layanan), dengan batas ketat `0.25 CPU` dan `256M RAM` serta *mock delay* `50–100 ms`.
5. **State, Queue & Dynamic Sharding (`redis-*`, `rabbitmq`, `etcd`):** Redis Sentinel HA menangani sesi login, cache anti-*stampede* (mutex lock), dan *distributed lock* anti-*double payment*; RabbitMQ menangani antrean pembayaran asinkron (`HTTP 202 Accepted`, `prefetch=30`); `etcd` menyimpan peta `12 Logical Shards` (`BigInt(NIK) % 12`) ke `3 Physical Shards`.
6. **Database HA (`pgbouncer-s1..s3`, `pgpool-s1..s3`, `pg-s1..s3-primary/standby`):** Tiga *uniform physical shards* dengan *transaction pooling* (PgBouncer), *read/write split* (Pgpool-II), serta replikasi WAL *streaming* + *auto-failover* Patroni PostgreSQL 16.
7. **Observability (`prometheus`, `grafana`, `cadvisor`):** *Auto-discovery* pod microservices via `dns_sd_configs`, metrik container via cAdvisor, dan dashboard Grafana *auto-provisioned* 6 panel.

---

## 2. Skema Jaringan Docker & Minimal Host Exposure

### Segmentasi 5 Network (`docker-compose.yml`)

| Network | Subnet | Sifat | Komponen Terhubung |
| :--- | :--- | :--- | :--- |
| `honeypot_net` | `172.20.10.0/24` | Terisolasi | `waf` (`.10.2`), `honeypot` (`.10.10`), `prometheus` (`.10.20`) |
| `frontend_net` | `172.20.20.0/24` | Publik-Facing | `waf` (`.20.10`), `keepalived-vip` (`.20.20`), `haproxy-1/2` (`.20.21-.22`), `kong-1/2` (`.20.31-.32`), `cdn-edge` (`.20.40`), `cdn-origin` (`.20.41`), `prometheus` (`.20.50`) |
| `backend_net` | `172.20.30.0/24` | Internal (`internal: true`) | `redis-master/replica/sentinel` (`.30.11-.13`), `rabbitmq` (`.30.20`), `minio-lb` (`.30.30`), `minio-1..4` (`.30.31-.34`), `cdn-origin` (`.30.41`), `kong-1/2` (`.30.51-.52`), `prometheus` (`.30.60`), `auth/kep/pajak-svc`, `minio-init` |
| `db_net` | `172.20.40.0/24` | Internal (`internal: true`) | `etcd` (`.40.10`), `etcd-init`, `pgbouncer-s1..s3` (`.40.21-.23`), `pgpool-s1..s3` (`.40.31-.33`), `pg-s1..s3` primary/standby (`.40.41-.46`), `auth/kep/pajak-svc` |
| `monitoring_net` | `172.20.50.0/24` | Observability | `prometheus` (`.50.10`), `grafana` (`.50.20`), `cadvisor` (`.50.30`) |

### Port yang Diekspos ke Host

| Port Host | Target Container | Fungsi |
| :---: | :--- | :--- |
| `80` / `443` | `waf` | **Single Entry Point** — Portal Warga (`/`), Console Demo (`/demo.html`), `/bukti/*`, & `/api/*` |
| `127.0.0.1:3000` | `grafana` | Dashboard monitoring (hanya loopback lokal) |
| `127.0.0.1:9090` | `prometheus` | UI & target scraping Prometheus (hanya loopback lokal) |

*Seluruh port internal (`cdn-edge`, `honeypot`, `pg-*`, `pgbouncer-*`, `pgpool-*`, `redis-*`, `rabbitmq`, `minio-*`, `etcd`, dan `cadvisor`) tertutup total dari host.*

---

## 3. Matriks Hak Akses Minimal (Least Privilege DB)

Setiap physical shard memakai basis data seragam `db_smartcity` (`config/postgres/init-shard.sql`) dengan peran minimal per layanan:

| Layanan | Target Database | User DB | Hak Akses |
| :--- | :--- | :--- | :--- |
| `auth-svc` | `db_smartcity` (via `pgbouncer-s1..s3`) | `svc_auth_ro` | `SELECT` saja pada tabel `users` |
| `kep-svc` | `db_smartcity` (via `pgbouncer-s1..s3`) | `svc_kep_rw` | `SELECT, INSERT, UPDATE` pada `penduduk` & `users` (tanpa `DROP`/`DELETE`) |
| `pajak-svc` | `db_smartcity` (via `pgbouncer-s1..s3`) | `svc_pajak_rw` | `SELECT, INSERT, UPDATE` pada `tagihan_pajak` & `pembayaran_pajak` (tanpa `DROP`/`DELETE`) |
| `pgpool-II` | Shard 1, 2, 3 (`pgpool-s1..s3`) | `pgpool_check` | Role `pg_monitor` untuk cek status *streaming replication* |
| `patroni` | Internal Klaster DB | `replicator` | Replikasi WAL & *leader election* via `etcd` |

---

## 4. Struktur Repositori & Modul Compose

```text
smartcity-cloud-infra/
├── docker-compose.yml                  # File induk: 5 isolated Docker networks
├── .env.example                        # Template environment (sanitized CHANGE_ME_*)
├── compose/
│   ├── 01-database.yml                 # etcd, 3x Patroni (Primary+Standby), Pgpool-II, PgBouncer
│   ├── 02-cache-queue-storage.yml      # Redis HA + Sentinel, RabbitMQ, MinIO 4-Node EC:2, Dual-Edge CDN
│   ├── 03-microservices.yml            # auth-svc, kep-svc, pajak-svc (0.25 CPU / 256M)
│   ├── 04-gateway-ingress-waf.yml      # Kong 1/2, HAProxy 1/2, Keepalived VIP, WAF, Honeypot
│   └── 05-monitoring.yml               # Prometheus, Grafana, cAdvisor
├── config/                             # Konfigurasi & Dockerfile tiap komponen infrastruktur
├── services/                           # Source code Node.js (auth, kependudukan, pajak, shared)
├── frontend/
│   ├── index.html                      # Portal Warga (http://localhost/)
│   └── demo.html                       # DevOps & Architecture Testing Console (http://localhost/demo.html)
├── tests/
│   ├── load-test.js                    # Skrip uji beban k6 fleksibel
│   └── load-test-3min.js               # Skrip uji beban bertahap 3 menit (10 -> 100 -> 500 -> 1000 VU)
├── scripts/generate_laporan_akhir.py   # Generator laporan Word & diagram topologi
├── docs_assets/                        # Aset diagram topologi (300 DPI)
└── Dokumentasi/                        # Diagram arsitektur & screenshot verifikasi P9–P16
```

---

## 5. Cara Setup, Menjalankan, & Scale-Out

1. Salin `.env.example` menjadi `.env` dan sesuaikan nilai placeholder `CHANGE_ME_*`:
   ```bash
   cp .env.example .env
   ```
   *(Variabel `COMPOSE_FILE` di `.env` sudah menggabungkan `docker-compose.yml` beserta kelima modul `compose/01..05`.)*
2. Jalankan seluruh stack (*baseline* 40 container aktif):
   ```bash
   docker compose up -d --build
   ```
3. Penskalalan horizontal untuk uji beban puncak (12 pod microservices / 46 container):
   ```bash
   docker compose up -d --scale auth-svc=4 --scale kep-svc=4 --scale pajak-svc=4
   ```
4. Jalankan uji beban `k6` 3 menit (`10 -> 100 -> 500 -> 1.000 VU`) di jaringan `frontend_net`:
   ```bash
   docker run --rm --network smartcity_frontend_net -i grafana/k6 run - < tests/load-test-3min.js
   ```

### Akses Antarmuka
- **Portal Warga:** `http://localhost/`
- **DevOps Testing Console:** `http://localhost/demo.html`
- **Grafana Dashboard:** `http://localhost:3000`
- **Prometheus Targets:** `http://localhost:9090/targets`
