const os = require('os');
const promClient = require('prom-client');

const INSTANCE_ID = os.hostname();
const MIN_DELAY = parseInt(process.env.MOCK_DELAY_MIN || '50', 10);
const MAX_DELAY = parseInt(process.env.MOCK_DELAY_MAX || '100', 10);

function simulateDelay() {
  const span = Math.max(0, MAX_DELAY - MIN_DELAY);
  const ms = MIN_DELAY + Math.floor(Math.random() * (span + 1));
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function setupMetrics(app, serviceName) {
  const register = new promClient.Registry();
  register.setDefaultLabels({ service: serviceName, instance: INSTANCE_ID });
  promClient.collectDefaultMetrics({ register });

  const httpRequestsTotal = new promClient.Counter({
    name: 'smartcity_http_requests_total',
    help: 'Total HTTP requests processed by microservice',
    labelNames: ['method', 'route', 'status'],
    registers: [register],
  });

  const httpDuration = new promClient.Histogram({
    name: 'smartcity_http_request_duration_seconds',
    help: 'HTTP request latency in seconds',
    labelNames: ['method', 'route', 'status'],
    buckets: [0.02, 0.05, 0.1, 0.15, 0.2, 0.35, 0.5, 1, 2],
    registers: [register],
  });

  app.use((req, res, next) => {
    if (req.path === '/metrics' || req.path === '/health') return next();
    const start = process.hrtime.bigint();
    res.on('finish', () => {
      const durationSec = Number(process.hrtime.bigint() - start) / 1e9;
      const route = req.route ? req.route.path : req.path;
      const labels = { method: req.method, route, status: String(res.statusCode) };
      httpRequestsTotal.inc(labels);
      httpDuration.observe(labels, durationSec);
    });
    next();
  });

  app.get('/metrics', async (_req, res) => {
    res.set('Content-Type', register.contentType);
    res.end(await register.metrics());
  });
}

module.exports = { INSTANCE_ID, simulateDelay, setupMetrics };
