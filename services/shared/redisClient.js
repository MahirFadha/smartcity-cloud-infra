const Redis = require('ioredis');

function createRedisClient(serviceName) {
  const client = new Redis({
    sentinels: [
      {
        host: process.env.REDIS_SENTINEL_HOST || 'redis-sentinel',
        port: parseInt(process.env.REDIS_SENTINEL_PORT || '26379', 10),
      },
    ],
    name: process.env.REDIS_MASTER_NAME || 'mymaster',
    password: process.env.REDIS_PASSWORD || 'RedisPass2026!',
    connectTimeout: 3000,
    maxRetriesPerRequest: 2,
    enableOfflineQueue: false,
    retryStrategy(times) {
      return Math.min(times * 500, 3000);
    },
    sentinelRetryStrategy(times) {
      return Math.min(times * 500, 3000);
    },
  });

  client.on('connect', () => {
    console.log(`[${serviceName}] Connected to Redis via Sentinel`);
  });

  client.on('error', (err) => {
    console.error(`[${serviceName}] Redis error (fail-open safe):`, err.message);
  });

  return client;
}

module.exports = { createRedisClient };
