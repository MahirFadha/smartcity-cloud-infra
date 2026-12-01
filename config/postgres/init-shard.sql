-- 1. User monitoring streaming replication untuk Pgpool-II
CREATE ROLE pgpool_check WITH LOGIN PASSWORD 'PgpoolCheck2026!';
GRANT pg_monitor TO pgpool_check;

-- 2. User Least Privilege untuk Microservices (Identik di 3 Shard)
CREATE ROLE svc_auth_ro WITH LOGIN PASSWORD 'AuthReadOnly2026!';
CREATE ROLE svc_kep_rw WITH LOGIN PASSWORD 'KepReadWrite2026!';
CREATE ROLE svc_pajak_rw WITH LOGIN PASSWORD 'PajakReadWrite2026!';

-- 3. Database Seragam Smart City
CREATE DATABASE db_smartcity;

\connect db_smartcity

-- Tabel Users (Autentikasi)
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    nik VARCHAR(16) UNIQUE NOT NULL,
    logical_shard_id SMALLINT NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(32) NOT NULL DEFAULT 'warga',
    created_at TIMESTAMP DEFAULT NOW()
);

-- Tabel Penduduk (Kependudukan)
CREATE TABLE penduduk (
    nik VARCHAR(16) PRIMARY KEY,
    logical_shard_id SMALLINT NOT NULL,
    nama VARCHAR(100) NOT NULL,
    alamat TEXT NOT NULL,
    kecamatan VARCHAR(60) NOT NULL,
    status_aktif BOOLEAN DEFAULT TRUE,
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Tabel Tagihan Pajak
CREATE TABLE tagihan_pajak (
    id SERIAL PRIMARY KEY,
    kode_billing VARCHAR(32) UNIQUE NOT NULL,
    nik VARCHAR(16) NOT NULL,
    logical_shard_id SMALLINT NOT NULL,
    jenis_pajak VARCHAR(40) NOT NULL,
    nominal BIGINT NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'UNPAID',
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Tabel Pembayaran Pajak (Idempotency Key + Unique Tagihan untuk Anti-Double Pay di level DB)
CREATE TABLE pembayaran_pajak (
    id SERIAL PRIMARY KEY,
    tagihan_id INT UNIQUE NOT NULL REFERENCES tagihan_pajak(id),
    logical_shard_id SMALLINT NOT NULL,
    idempotency_key VARCHAR(64) UNIQUE NOT NULL,
    nominal_bayar BIGINT NOT NULL,
    bukti_url TEXT,
    paid_at TIMESTAMP DEFAULT NOW()
);

-- Indeks Performa & Indeks Migrasi Logical Shard
CREATE INDEX idx_users_ls ON users(logical_shard_id);
CREATE INDEX idx_penduduk_ls ON penduduk(logical_shard_id);
CREATE INDEX idx_penduduk_kecamatan ON penduduk(kecamatan);
CREATE INDEX idx_tagihan_ls ON tagihan_pajak(logical_shard_id);
CREATE INDEX idx_tagihan_nik ON tagihan_pajak(nik);
CREATE INDEX idx_tagihan_status ON tagihan_pajak(status);
CREATE INDEX idx_pembayaran_ls ON pembayaran_pajak(logical_shard_id);

-- Seed 1.000 Warga Dummy Terbagi Rata ke 12 Logical Shards (BigInt(NIK) % 12)
WITH raw_data AS (
    SELECT
        g,
        '357801' || LPAD(g::text, 10, '0') AS nik,
        (('357801' || LPAD(g::text, 10, '0'))::BIGINT % 12)::SMALLINT AS ls_id
    FROM generate_series(1, 1000) AS g
)
INSERT INTO users (nik, logical_shard_id, password_hash, role)
SELECT nik, ls_id, 'hashed_password_demo_2026', 'warga'
FROM raw_data
WHERE ls_id BETWEEN :min_ls AND :max_ls;

WITH raw_data AS (
    SELECT
        g,
        '357801' || LPAD(g::text, 10, '0') AS nik,
        (('357801' || LPAD(g::text, 10, '0'))::BIGINT % 12)::SMALLINT AS ls_id
    FROM generate_series(1, 1000) AS g
)
INSERT INTO penduduk (nik, logical_shard_id, nama, alamat, kecamatan)
SELECT
    nik,
    ls_id,
    'Warga SmartCity ' || g,
    'Jl. Gunung Anyar No. ' || g || ', Surabaya',
    CASE (g % 4)
        WHEN 0 THEN 'Gunung Anyar'
        WHEN 1 THEN 'Rungkut'
        WHEN 2 THEN 'Sukolilo'
        ELSE 'Wonokromo'
    END
FROM raw_data
WHERE ls_id BETWEEN :min_ls AND :max_ls;

WITH raw_data AS (
    SELECT
        g,
        '357801' || LPAD(g::text, 10, '0') AS nik,
        (('357801' || LPAD(g::text, 10, '0'))::BIGINT % 12)::SMALLINT AS ls_id
    FROM generate_series(1, 1000) AS g
)
INSERT INTO tagihan_pajak (kode_billing, nik, logical_shard_id, jenis_pajak, nominal, status)
SELECT
    'PJK2026-' || LPAD(g::text, 6, '0'),
    nik,
    ls_id,
    CASE (g % 3)
        WHEN 0 THEN 'PBB-P2'
        WHEN 1 THEN 'PKB'
        ELSE 'RETRIBUSI'
    END,
    (150000 + (g % 10) * 50000),
    'UNPAID'
FROM raw_data
WHERE ls_id BETWEEN :min_ls AND :max_ls;

-- Penerapan Hak Akses Minimal (Least Privilege)
REVOKE ALL ON DATABASE db_smartcity FROM PUBLIC;
GRANT CONNECT ON DATABASE db_smartcity TO svc_auth_ro, svc_kep_rw, svc_pajak_rw, pgpool_check;
GRANT USAGE ON SCHEMA public TO svc_auth_ro, svc_kep_rw, svc_pajak_rw;

-- svc_auth_ro: HANYA SELECT pada tabel users
GRANT SELECT ON TABLE users TO svc_auth_ro;

-- svc_kep_rw: SELECT, INSERT, UPDATE pada penduduk & users (tanpa DROP/DELETE)
GRANT SELECT, INSERT, UPDATE ON TABLE penduduk, users TO svc_kep_rw;
GRANT USAGE, SELECT ON SEQUENCE users_id_seq TO svc_kep_rw;

-- svc_pajak_rw: SELECT, INSERT, UPDATE pada tagihan_pajak & pembayaran_pajak (tanpa DROP/DELETE)
GRANT SELECT, INSERT, UPDATE ON TABLE tagihan_pajak, pembayaran_pajak TO svc_pajak_rw;
GRANT USAGE, SELECT ON SEQUENCE tagihan_pajak_id_seq, pembayaran_pajak_id_seq TO svc_pajak_rw;
