const { Pool } = require('pg');

const DEFAULT_SHARD_MAP = {
  '0': 'pgbouncer-s1', '1': 'pgbouncer-s1', '2': 'pgbouncer-s1', '3': 'pgbouncer-s1',
  '4': 'pgbouncer-s2', '5': 'pgbouncer-s2', '6': 'pgbouncer-s2', '7': 'pgbouncer-s2',
  '8': 'pgbouncer-s3', '9': 'pgbouncer-s3', '10': 'pgbouncer-s3', '11': 'pgbouncer-s3',
};

const SHARD_MAP_KEY_B64 = Buffer.from('/smartcity/shard_map').toString('base64');

class LogicalShardRouter {
  constructor({ dbUser, dbPassword, dbName, serviceName }) {
    this.dbUser = dbUser;
    this.dbPassword = dbPassword;
    this.dbName = dbName || 'db_smartcity';
    this.serviceName = serviceName;
    this.etcdUrl = process.env.ETCD_URL || 'http://etcd:2379';
    this.shardMap = { ...DEFAULT_SHARD_MAP };
    this.shardMapSource = 'default-fallback';
    this.pools = new Map();
    this.lastSyncAt = null;
  }

  async init() {
    await this.refreshShardMap();
    // Poll etcd setiap 10 detik agar perubahan peta shard otomatis terbaca tanpa restart pod
    const timer = setInterval(() => this.refreshShardMap(), 10000);
    timer.unref();
  }

  async refreshShardMap() {
    try {
      const res = await fetch(`${this.etcdUrl}/v3/kv/range`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ key: SHARD_MAP_KEY_B64 }),
        signal: AbortSignal.timeout(2500),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      if (data.kvs && data.kvs.length > 0 && data.kvs[0].value) {
        const decoded = Buffer.from(data.kvs[0].value, 'base64').toString('utf8');
        const parsed = JSON.parse(decoded);
        if (Object.keys(parsed).length === 12) {
          this.shardMap = parsed;
          this.shardMapSource = 'etcd:/smartcity/shard_map';
          this.lastSyncAt = new Date().toISOString();
        }
      }
    } catch (err) {
      console.warn(`[${this.serviceName}] etcd shard_map sync fallback:`, err.message);
    }
  }

  computeLogicalShard(nik) {
    if (!nik || !/^\d+$/.test(String(nik))) {
      throw new Error('NIK harus berupa angka yang valid');
    }
    return Number(BigInt(String(nik)) % 12n);
  }

  getPool(host) {
    if (!this.pools.has(host)) {
      const pool = new Pool({
        host,
        port: 6432,
        user: this.dbUser,
        password: this.dbPassword,
        database: this.dbName,
        max: 10,
        idleTimeoutMillis: 15000,
        connectionTimeoutMillis: 5000,
      });
      pool.on('error', (err) => {
        console.error(`[${this.serviceName}] PG pool error (${host}):`, err.message);
      });
      this.pools.set(host, pool);
    }
    return this.pools.get(host);
  }

  resolve(nik) {
    const logicalShardId = this.computeLogicalShard(nik);
    const physicalShard = this.shardMap[String(logicalShardId)] || DEFAULT_SHARD_MAP[String(logicalShardId)];
    const pool = this.getPool(physicalShard);
    return { logicalShardId, physicalShard, pool };
  }
}

module.exports = { LogicalShardRouter };
