const crypto = require('crypto');
const express = require('express');
const { INSTANCE_ID, simulateDelay, setupMetrics } = require('../shared/utils');
const { createRedisClient } = require('../shared/redisClient');
const { LogicalShardRouter } = require('../shared/shardRouter');

const SERVICE_NAME = 'auth-svc';
const PORT = parseInt(process.env.PORT || '3001', 10);

const app = express();
app.use(express.json());
setupMetrics(app, SERVICE_NAME);

const redis = createRedisClient(SERVICE_NAME);
const shardRouter = new LogicalShardRouter({
  dbUser: process.env.SVC_AUTH_DB_USER || 'svc_auth_ro',
  dbPassword: process.env.SVC_AUTH_DB_PASS || 'AuthReadOnly2026!',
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

app.post('/api/auth/login', async (req, res) => {
  try {
    await simulateDelay();
    const { nik, password } = req.body || {};
    if (!nik || !/^\d+$/.test(String(nik))) {
      return res.status(400).json({ error: 'NIK tidak valid' });
    }
    if (!password) {
      return res.status(400).json({ error: 'Password wajib diisi' });
    }

    const { logicalShardId, physicalShard, pool } = shardRouter.resolve(nik);
    const cacheKey = `auth:user:${nik}`;
    let user = null;
    let cacheStatus = 'MISS';

    try {
      const cached = await redis.get(cacheKey);
      if (cached) {
        user = JSON.parse(cached);
        cacheStatus = 'HIT';
      }
    } catch (_) {
      cacheStatus = 'BYPASS';
    }

    if (!user) {
      const result = await pool.query(
        'SELECT id, nik, logical_shard_id, password_hash, role FROM users WHERE nik = $1',
        [String(nik)]
      );
      if (result.rows.length === 0) {
        return res.status(401).json({ error: 'NIK tidak terdaftar' });
      }
      user = result.rows[0];
      try {
        await redis.set(cacheKey, JSON.stringify(user), 'EX', 300);
      } catch (_) {}
    }

    if (password !== 'demo123' && password !== user.password_hash) {
      return res.status(401).json({ error: 'Password salah' });
    }

    const token = crypto.randomUUID();
    const sessionData = {
      nik: user.nik,
      role: user.role,
      logicalShardId,
      physicalShard,
      issuedAt: new Date().toISOString(),
    };

    let sessionStored = false;
    try {
      await redis.set(`session:${token}`, JSON.stringify(sessionData), 'EX', 3600);
      sessionStored = true;
    } catch (_) {}

    return res.json({
      message: 'Login berhasil',
      token,
      nik: user.nik,
      role: user.role,
      logicalShardId,
      physicalShard,
      cache: cacheStatus,
      sessionStored,
      servedBy: INSTANCE_ID,
    });
  } catch (err) {
    console.error(`[${SERVICE_NAME}] login error:`, err.message);
    return res.status(500).json({ error: 'Internal server error', detail: err.message });
  }
});

app.get('/api/auth/verify', async (req, res) => {
  try {
    await simulateDelay();
    const authHeader = req.headers.authorization || '';
    const token = authHeader.replace(/^Bearer\s+/i, '').trim();
    if (!token) {
      return res.status(401).json({ valid: false, error: 'Token tidak ditemukan' });
    }
    const raw = await redis.get(`session:${token}`);
    if (!raw) {
      return res.status(401).json({ valid: false, error: 'Sesi tidak valid atau kedaluwarsa' });
    }
    return res.json({
      valid: true,
      session: JSON.parse(raw),
      servedBy: INSTANCE_ID,
    });
  } catch (err) {
    return res.status(503).json({ valid: false, error: 'Redis session store tidak terjangkau' });
  }
});

app.post('/api/auth/logout', async (req, res) => {
  const authHeader = req.headers.authorization || '';
  const token = authHeader.replace(/^Bearer\s+/i, '').trim();
  if (token) {
    try {
      await redis.del(`session:${token}`);
    } catch (_) {}
  }
  return res.json({ message: 'Logout berhasil', servedBy: INSTANCE_ID });
});

shardRouter.init().then(() => {
  app.listen(PORT, '0.0.0.0', () => {
    console.log(`[${SERVICE_NAME}] listening on port ${PORT} (instance: ${INSTANCE_ID})`);
  });
});
