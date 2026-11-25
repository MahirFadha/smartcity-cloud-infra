# Portal Satu Pintu Smart City — High-Availability Cloud Infrastructure

Proyek simulasi arsitektur *cloud computing* berskala besar menggunakan Docker Compose dengan pemisahan jaringan (*network segmentation*), *high availability* berlapis, isolasi kegagalan (*bulkhead pattern*), dan pengujian beban bertahap hingga 1.000 Virtual Users (target SLA `< 200ms`, *error rate* `< 1%`).

## 1. Skema Jaringan Docker

| Network | Subnet | Sifat | Komponen Terhubung |
| :--- | :--- | :--- | :--- |
| `honeypot_net` | `172.20.10.0/24` | Terisolasi | `honeypot`, `waf` (redirect satu arah) |
| `frontend_net` | `172.20.20.0/24` | Publik (Port 80/443/8080) | `waf`, `web-portal`, `haproxy-1/2`, `kong-1/2`, `cdn-edge`, `cdn-origin` |
| `backend_net` | `172.20.30.0/24` | Internal (`internal: true`) | `kong-1/2`, `auth-svc`, `kep-svc`, `pajak-svc`, `redis-*`, `rabbitmq`, `minio-*`, `cdn-origin` |
| `db_net` | `172.20.40.0/24` | Internal (`internal: true`) | `auth-svc`, `kep-svc`, `pajak-svc`, `pgbouncer-*`, `pgpool-*`, `pg-*`, `etcd` |
| `monitoring_net` | `172.20.50.0/24` | Internal + UI Port 3000 | `cadvisor`, `prometheus`, `grafana`, dan target metrik |

## 2. Port yang Diekspos ke Host (Prinsip Minimal Exposure)

| Port Host | Target Container | Fungsi |
| :---: | :--- | :--- |
| `80` / `443` | `waf` | Pintu utama Web Portal & seluruh `/api/*` |
| `8080` | `cdn-edge` | Pengiriman aset statis & unduh bukti bayar (*pull-on-demand*) |
| `2222` | `honeypot` | Port jebakan SSH untuk pencatatan aktivitas mencurigakan |
| `3000` | `grafana` | Dashboard monitoring CPU, RAM, RPS, dan latensi |

*Catatan: Seluruh port database (`5432`), Redis (`6379`), RabbitMQ (`5672`), MinIO (`9000`), dan etcd (`2379`) tidak diekspos ke host.*

## 3. Matriks Hak Akses Minimal (Least Privilege)

| Layanan | Target Database | User DB | Hak Akses |
| :--- | :--- | :--- | :--- |
| `auth-svc` | `db_kependudukan` (via `pgbouncer-kep`) | `svc_auth_ro` | `SELECT` saja pada tabel pengguna |
| `kep-svc` | `db_kependudukan` (via `pgbouncer-kep`) | `svc_kep_rw` | `SELECT, INSERT, UPDATE` pada `db_kependudukan` |
| `pajak-svc` | `db_pajak` (via `pgbouncer-pajak`) | `svc_pajak_rw` | `SELECT, INSERT, UPDATE` pada `db_pajak` + tulis bucket `bukti-bayar` MinIO |
| `pgpool-II` | Klaster Kependudukan & Pajak | `pgpool_check` | Cek status *streaming replication* (`pg_monitor` / *read-only check*) |
| `patroni` | Internal Klaster DB | `replicator` | Replikasi WAL & manajemen *failover* via `etcd` |

## 4. Batasan Resource Aplikasi (Ketentuan Proyek)

- Setiap container *microservice* (`auth-svc`, `kep-svc`, `pajak-svc`) dibatasi ketat pada **`cpus: '0.25'`** dan **`memory: 256M`** dengan *mock API delay* **50–100 ms**.
- Penskalalan horizontal dilakukan via:
  ```bash
  docker compose up -d --scale auth-svc=3 --scale kep-svc=3 --scale pajak-svc=4
  ```

## 5. Cara Setup Awal

1. Salin `.env.example` menjadi `.env`.
2. Aktifkan modul bertahap pada variabel `COMPOSE_FILE` di dalam `.env`.
3. Jalankan `docker compose up -d`.
