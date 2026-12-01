const http = require('http');
const net = require('net');
const fs = require('fs');

const LOG_FILE = '/tmp/honeypot-attacks.log';
const attackCounts = {
  SQLI: 0,
  XSS: 0,
  LFI_OR_PROBE: 0,
  MALICIOUS_SCANNER: 0,
  SSH_PROBE: 0,
  OTHER: 0,
};
const recentAttacks = [];

function recordAttack(entry) {
  const bucket = attackCounts[entry.threat] !== undefined ? entry.threat : 'OTHER';
  attackCounts[bucket] += 1;
  recentAttacks.push(entry);
  if (recentAttacks.length > 100) recentAttacks.shift();
  const line = JSON.stringify(entry);
  console.log(`[HONEYPOT_TRAP] ${line}`);
  fs.appendFile(LOG_FILE, `${line}\n`, () => {});
}

// 1. HTTP Trap Server (menerima pengalihan serangan dari WAF)
const httpServer = http.createServer((req, res) => {
  if (req.url === '/honeypot-health') {
    res.writeHead(200, { 'Content-Type': 'text/plain' });
    return res.end('honeypot-ok\n');
  }

  if (req.url === '/honeypot-logs') {
    res.writeHead(200, { 'Content-Type': 'application/json' });
    return res.end(JSON.stringify({ counts: attackCounts, recent: recentAttacks.slice(-20) }, null, 2));
  }

  if (req.url === '/metrics') {
    const lines = [
      '# HELP smartcity_honeypot_attacks_total Total malicious requests trapped by honeypot',
      '# TYPE smartcity_honeypot_attacks_total counter',
    ];
    for (const [threat, count] of Object.entries(attackCounts)) {
      lines.push(`smartcity_honeypot_attacks_total{threat="${threat}"} ${count}`);
    }
    res.writeHead(200, { 'Content-Type': 'text/plain; version=0.0.4' });
    return res.end(`${lines.join('\n')}\n`);
  }

  const threat = req.headers['x-waf-threat'] || 'OTHER';
  const entry = {
    timestamp: new Date().toISOString(),
    protocol: 'HTTP',
    threat,
    sourceIp: req.headers['x-forwarded-for'] || req.headers['x-real-ip'] || req.socket.remoteAddress,
    method: req.method,
    uri: req.headers['x-original-uri'] || req.url,
    userAgent: req.headers['user-agent'] || '-',
  };
  recordAttack(entry);

  // Respon jebakan (decoy) agar penyerang terisolasi di honeypot_net
  res.writeHead(403, {
    'Content-Type': 'application/json',
    'X-Honeypot-Trap': 'ACTIVE',
  });
  res.end(
    JSON.stringify({
      status: 'blocked',
      message: 'Access denied — security incident recorded in isolated honeypot',
      threat,
      incidentId: `HP-${Date.now()}`,
    })
  );
});

httpServer.listen(8080, '0.0.0.0', () => {
  console.log('[honeypot] HTTP trap listening on 0.0.0.0:8080');
});

// 2. TCP SSH/Admin Decoy Server (Port 2222)
const tcpServer = net.createServer((socket) => {
  const entry = {
    timestamp: new Date().toISOString(),
    protocol: 'TCP_SSH_2222',
    threat: 'SSH_PROBE',
    sourceIp: socket.remoteAddress,
  };
  recordAttack(entry);
  socket.write('SSH-2.0-OpenSSH_8.9p1 SmartCity-Honeypot-Decoy\r\n');
  socket.setTimeout(3000, () => socket.end());
  socket.on('error', () => {});
});

tcpServer.listen(2222, '0.0.0.0', () => {
  console.log('[honeypot] SSH decoy trap listening on 0.0.0.0:2222');
});
