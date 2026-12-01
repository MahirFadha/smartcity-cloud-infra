const crypto = require('crypto');
const express = require('express');
const amqp = require('amqplib');
const Minio = require('minio');
const { INSTANCE_ID, simulateDelay, setupMetrics } = require('../shared/utils');
const { createRedisClient } = require('../shared/redisClient');
const { LogicalShardRouter } = require('../shared/shardRouter');

const SERVICE_NAME = 'pajak-svc';
const PORT = parseInt(process.env.PORT || '3003', 10);
const QUEUE_NAME = 'pajak_payment_queue';
const RABBITMQ_URL = process.env.RABBITMQ_URL || 'amqp://smartcity:RabbitPass2026!@rabbitmq:5672';

const app = express();
app.use(express.json());
setupMetrics(app, SERVICE_NAME);

const redis = createRedisClient(SERVICE_NAME);
const shardRouter = new LogicalShardRouter({
  dbUser: process.env.SVC_PAJAK_DB_USER || 'svc_pajak_rw',
  dbPassword: process.env.SVC_PAJAK_DB_PASS || 'PajakReadWrite2026!',
  dbName: process.env.DB_NAME || 'db_smartcity',
  serviceName: SERVICE_NAME,
});

const minioClient = new Minio.Client({
  endPoint: process.env.MINIO_HOST || 'minio-lb',
  port: parseInt(process.env.MINIO_PORT || '9000', 10),
  useSSL: false,
  accessKey: process.env.MINIO_ROOT_USER || 'smartcityadmin',
  secretKey: process.env.MINIO_ROOT_PASSWORD || 'MinioSecret2026!',
});

let amqpChannel = null;
let workerReady = false;

async function processPaymentMessage(payload) {
  const { nik, kode_billing, idempotency_key } = payload;
  const { logicalShardId, physicalShard, pool } = shardRouter.resolve(nik);
  const client = await pool.connect();

  try {
    await client.query('BEGIN');
    const billRes = await client.query(
      'SELECT id, kode_billing, nik, jenis_pajak, nominal, status FROM tagihan_pajak WHERE kode_billing = $1 AND nik = $2 FOR UPDATE',
      [kode_billing, String(nik)]
    );

    if (billRes.rows.length === 0) {
      await client.query('ROLLBACK');
      try {
        await redis.set(
          `paystatus:${kode_billing}`,
          JSON.stringify({ status: 'NOT_FOUND', kode_billing, processedBy: INSTANCE_ID }),
          'EX',
          3600
        );
      } catch (_) {}
      return;
    }

    const bill = billRes.rows[0];
    const buktiFilename = `${kode_billing}.txt`;
    const buktiUrl = `/bukti/${buktiFilename}`;

    if (bill.status !== 'PAID') {
      await client.query(
        "UPDATE tagihan_pajak SET status = 'PAID', updated_at = NOW() WHERE id = $1",
        [bill.id]
      );
      await client.query(
        `INSERT INTO pembayaran_pajak (tagihan_id, logical_shard_id, idempotency_key, nominal_bayar, bukti_url)
         VALUES ($1, $2, $3, $4, $5)
         ON CONFLICT DO NOTHING`,
        [bill.id, logicalShardId, idempotency_key, bill.nominal, buktiUrl]
      );
    }

    await client.query('COMMIT');

    // Upload bukti bayar ke MinIO 4-Node cluster (bucket: bukti-bayar)
    const receiptText = [
      '=== BUKTI PEMBAYARAN PAJAK SMART CITY ===',
      `Kode Billing     : ${bill.kode_billing}`,
      `NIK              : ${bill.nik}`,
      `Jenis Pajak      : ${bill.jenis_pajak}`,
      `Nominal          : Rp ${Number(bill.nominal).toLocaleString('id-ID')}`,
      `Status           : LUNAS (PAID)`,
      `Idempotency Key  : ${idempotency_key}`,
      `Logical Shard    : ${logicalShardId} (${physicalShard})`,
      `Diproses Oleh    : ${INSTANCE_ID}`,
      `Waktu            : ${new Date().toISOString()}`,
      '=========================================',
    ].join('\n');

    try {
      const buf = Buffer.from(receiptText, 'utf8');
      await minioClient.putObject('bukti-bayar', buktiFilename, buf, buf.length, {
        'Content-Type': 'text/plain; charset=utf-8',
      });
    } catch (minioErr) {
      console.error(`[${SERVICE_NAME}] MinIO upload warning (${kode_billing}):`, minioErr.message);
    }

    try {
      await redis.del(`pajak:tagihan:${nik}`);
      await redis.set(`paid:${kode_billing}`, '1', 'EX', 3600);
      await redis.set(
        `paystatus:${kode_billing}`,
        JSON.stringify({
          status: 'PAID',
          kode_billing,
          nik,
          nominal: bill.nominal,
          bukti_url: buktiUrl,
          logicalShardId,
          physicalShard,
          processedBy: INSTANCE_ID,
          paidAt: new Date().toISOString(),
        }),
        'EX',
        3600
      );
    } catch (_) {}
  } catch (err) {
    await client.query('ROLLBACK').catch(() => {});
    throw err;
  } finally {
    client.release();
    try {
      await redis.del(`lock:pay:${kode_billing}`);
    } catch (_) {}
  }
}

async function connectRabbitMQ() {
  try {
    const conn = await amqp.connect(RABBITMQ_URL);
    conn.on('error', (err) => console.error(`[${SERVICE_NAME}] AMQP error:`, err.message));
    conn.on('close', () => {
      amqpChannel = null;
      workerReady = false;
      console.warn(`[${SERVICE_NAME}] AMQP closed, reconnecting in 3s...`);
      setTimeout(connectRabbitMQ, 3000);
    });

    const ch = await conn.createChannel();
    await ch.assertQueue(QUEUE_NAME, { durable: true });
    await ch.prefetch(30); // Sesuai diagram: Worker Pull (prefetch=30)

    amqpChannel = ch;
    workerReady = true;
    console.log(`[${SERVICE_NAME}] RabbitMQ worker active (queue=${QUEUE_NAME}, prefetch=30)`);

    ch.consume(QUEUE_NAME, async (msg) => {
      if (!msg) return;
      try {
        const payload = JSON.parse(msg.content.toString());
        await processPaymentMessage(payload);
        ch.ack(msg);
      } catch (err) {
        console.error(`[${SERVICE_NAME}] Worker processing failed:`, err.message);
        ch.nack(msg, false, false);
      }
    });
  } catch (err) {
    console.error(`[${SERVICE_NAME}] RabbitMQ connect failed, retrying in 3s:`, err.message);
    setTimeout(connectRabbitMQ, 3000);
  }
}

app.get('/health', (_req, res) => {
  res.json({
    status: 'ok',
    service: SERVICE_NAME,
    instance: INSTANCE_ID,
    workerReady,
    shardMapSource: shardRouter.shardMapSource,
  });
});

// Jalur Sinkron: Cek Tagihan Pajak
app.get('/api/pajak/tagihan/:nik', async (req, res) => {
  try {
    await simulateDelay();
    const { nik } = req.params;
    if (!/^\d+$/.test(String(nik))) {
      return res.status(400).json({ error: 'NIK tidak valid' });
    }

    const { logicalShardId, physicalShard, pool } = shardRouter.resolve(nik);
    const cacheKey = `pajak:tagihan:${nik}`;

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

    const result = await pool.query(
      'SELECT id, kode_billing, nik, logical_shard_id, jenis_pajak, nominal, status, updated_at FROM tagihan_pajak WHERE nik = $1 ORDER BY id ASC',
      [String(nik)]
    );

    try {
      await redis.set(cacheKey, JSON.stringify(result.rows), 'EX', 60);
    } catch (_) {}

    return res.json({
      data: result.rows,
      logicalShardId,
      physicalShard,
      cache: 'MISS',
      servedBy: INSTANCE_ID,
    });
  } catch (err) {
    console.error(`[${SERVICE_NAME}] GET tagihan error:`, err.message);
    return res.status(500).json({ error: 'Internal server error', detail: err.message });
  }
});

// Jalur Asinkron (Peak Shaving): Antrekan Pembayaran ke RabbitMQ -> HTTP 202 Accepted
app.post('/api/pajak/bayar', async (req, res) => {
  try {
    await simulateDelay();
    const { nik, kode_billing } = req.body || {};
    const idempotency_key = (req.body && req.body.idempotency_key) || crypto.randomUUID();

    if (!nik || !/^\d+$/.test(String(nik)) || !kode_billing) {
      return res.status(400).json({ error: 'nik dan kode_billing wajib diisi' });
    }
    if (!amqpChannel) {
      return res.status(503).json({ error: 'Antrean RabbitMQ sedang tidak tersedia' });
    }

    // Distributed Lock Anti-Double Pay (Redis TTL 30 detik)
    try {
      const alreadyPaid = await redis.get(`paid:${kode_billing}`);
      if (alreadyPaid) {
        return res.status(409).json({
          error: 'Tagihan sudah lunas (anti-double pay)',
          kode_billing,
          bukti_url: `/bukti/${kode_billing}.txt`,
        });
      }

      const lockOk = await redis.set(`lock:pay:${kode_billing}`, idempotency_key, 'EX', 30, 'NX');
      if (lockOk !== 'OK') {
        return res.status(409).json({
          error: 'Pembayaran untuk kode billing ini sedang diproses (anti-double pay)',
          kode_billing,
        });
      }
    } catch (_) {}

    const msgPayload = {
      nik: String(nik),
      kode_billing: String(kode_billing),
      idempotency_key,
      queuedAt: new Date().toISOString(),
    };

    amqpChannel.sendToQueue(QUEUE_NAME, Buffer.from(JSON.stringify(msgPayload)), {
      persistent: true,
    });

    try {
      await redis.set(
        `paystatus:${kode_billing}`,
        JSON.stringify({ status: 'QUEUED', kode_billing, nik, queuedBy: INSTANCE_ID }),
        'EX',
        3600
      );
    } catch (_) {}

    return res.status(202).json({
      status: 'QUEUED',
      message: 'Pembayaran diterima dan masuk antrean RabbitMQ',
      kode_billing,
      idempotency_key,
      bukti_url: `/bukti/${kode_billing}.txt`,
      servedBy: INSTANCE_ID,
    });
  } catch (err) {
    console.error(`[${SERVICE_NAME}] POST bayar error:`, err.message);
    return res.status(500).json({ error: 'Internal server error', detail: err.message });
  }
});

// Cek Status Pembayaran & URL Bukti Bayar
app.get('/api/pajak/status/:kode_billing', async (req, res) => {
  const { kode_billing } = req.params;
  try {
    const raw = await redis.get(`paystatus:${kode_billing}`);
    if (raw) {
      return res.json(JSON.parse(raw));
    }
    return res.status(404).json({ status: 'UNKNOWN', kode_billing });
  } catch (err) {
    return res.status(503).json({ error: 'Redis tidak terjangkau' });
  }
});

shardRouter.init().then(() => {
  connectRabbitMQ();
  app.listen(PORT, '0.0.0.0', () => {
    console.log(`[${SERVICE_NAME}] listening on port ${PORT} (instance: ${INSTANCE_ID})`);
  });
});
