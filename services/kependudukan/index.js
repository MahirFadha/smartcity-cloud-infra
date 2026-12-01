const express = require('express');
const { INSTANCE_ID, simulateDelay, setupMetrics } = require('../shared/utils');
const { createRedisClient } = require('../shared/redisClient');
const { LogicalShardRouter } = require('../shared/shardRouter');

const SERVICE_NAME = 'kep-svc';
const PORT = parseInt(process.env.PORT || '3002', 10);

const app = express();
app.use(express.json());
setupMetrics(app, SERVICE_NAME);

const redis = createRedisClient(SERVICE_NAME);
const shardRouter = new LogicalShardRouter({
  dbUser: process.env.SVC_KEP_DB_USER || 'svc_kep_rw',
  dbPassword: process.env.SVC_KEP_DB_PASS || 'KepReadWrite2026!',
  dbName: process.env.DB_NAME || 'db_smartcity',
  serviceName: SERVICE_NAME,
});

app.get('/health', (_req, res) => {
  res.json({
    status: 'ok',
    service: SERVICE_NAME,
    instance: INSTANCE_ID,
    shardMapSource: shardRouter.shardMapSource,
  });
});

app.get('/api/kependudukan/:nik', async (req, res) => {
  try {
    await simulateDelay();
    const { nik } = req.params;
    if (!/^\d+$/.test(String(nik))) {
      return res.status(400).json({ error: 'NIK tidak valid' });
    }

    const { logicalShardId, physicalShard, pool } = shardRouter.resolve(nik);
    const cacheKey = `kep:nik:${nik}`;
    const lockKey = `lock:kep:${nik}`;

    // 1. Cek cache Redis terlebih dahulu
    try {
      const cached = await redis.get(cacheKey);
      if (cached) {
        return res.json({
          data: JSON.parse(cached),
          logicalShardId,
          physicalShard,
          cache: 'HIT',
          servedBy: INSTANCE_ID,
        });
      }
    } catch (_) {}

    // 2. Mutex Lock anti-Cache Stampede saat cache MISS
    let lockAcquired = false;
    try {
      const ok = await redis.set(lockKey, INSTANCE_ID, 'PX', 3000, 'NX');
      lockAcquired = ok === 'OK';
    } catch (_) {
      lockAcquired = true; // Fail-open jika Redis mati
    }

    if (!lockAcquired) {
      await new Promise((r) => setTimeout(r, 80));
      try {
        const retryCached = await redis.get(cacheKey);
        if (retryCached) {
          return res.json({
            data: JSON.parse(retryCached),
            logicalShardId,
            physicalShard,
            cache: 'HIT_AFTER_LOCK',
            servedBy: INSTANCE_ID,
          });
        }
      } catch (_) {}
    }

    try {
      const result = await pool.query(
        'SELECT nik, logical_shard_id, nama, alamat, kecamatan, status_aktif, updated_at FROM penduduk WHERE nik = $1',
        [String(nik)]
      );
      if (result.rows.length === 0) {
        return res.status(404).json({ error: 'Data penduduk tidak ditemukan', logicalShardId, physicalShard });
      }
      const row = result.rows[0];
      try {
        await redis.set(cacheKey, JSON.stringify(row), 'EX', 120);
      } catch (_) {}

      return res.json({
        data: row,
        logicalShardId,
        physicalShard,
        cache: 'MISS',
        servedBy: INSTANCE_ID,
      });
    } finally {
      if (lockAcquired) {
        try {
          await redis.del(lockKey);
        } catch (_) {}
      }
    }
  } catch (err) {
    console.error(`[${SERVICE_NAME}] GET error:`, err.message);
    return res.status(500).json({ error: 'Internal server error', detail: err.message });
  }
});

app.put('/api/kependudukan/:nik', async (req, res) => {
  try {
    await simulateDelay();
    const { nik } = req.params;
    const { nama, alamat, kecamatan } = req.body || {};
    if (!/^\d+$/.test(String(nik))) {
      return res.status(400).json({ error: 'NIK tidak valid' });
    }
    if (!nama && !alamat && !kecamatan) {
      return res.status(400).json({ error: 'Minimal satu field (nama, alamat, kecamatan) wajib diisi' });
    }

    const { logicalShardId, physicalShard, pool } = shardRouter.resolve(nik);
    const result = await pool.query(
      `UPDATE penduduk
       SET nama = COALESCE($2, nama),
           alamat = COALESCE($3, alamat),
           kecamatan = COALESCE($4, kecamatan),
           updated_at = NOW()
       WHERE nik = $1
       RETURNING nik, logical_shard_id, nama, alamat, kecamatan, status_aktif, updated_at`,
      [String(nik), nama || null, alamat || null, kecamatan || null]
    );

    if (result.rows.length === 0) {
      return res.status(404).json({ error: 'Data penduduk tidak ditemukan' });
    }

    try {
      await redis.del(`kep:nik:${nik}`);
    } catch (_) {}

    return res.json({
      message: 'Data kependudukan berhasil diperbarui',
      data: result.rows[0],
      logicalShardId,
      physicalShard,
      cacheInvalidated: true,
      servedBy: INSTANCE_ID,
    });
  } catch (err) {
    console.error(`[${SERVICE_NAME}] PUT error:`, err.message);
    return res.status(500).json({ error: 'Internal server error', detail: err.message });
  }
});

shardRouter.init().then(() => {
  app.listen(PORT, '0.0.0.0', () => {
    console.log(`[${SERVICE_NAME}] listening on port ${PORT} (instance: ${INSTANCE_ID})`);
  });
});
