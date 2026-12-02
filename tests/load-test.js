import http from 'k6/http';
import { check, sleep } from 'k6';

const BASE_URL = __ENV.BASE_URL || 'http://waf';
const TARGET_VUS = parseInt(__ENV.VUS || '200', 10);
const HOLD_DURATION = __ENV.DURATION || '30s';

export const options = {
  stages: [
    { duration: '15s', target: TARGET_VUS },
    { duration: HOLD_DURATION, target: TARGET_VUS },
    { duration: '10s', target: 0 },
  ],
  thresholds: {
    http_req_duration: ['p(95)<200'],
    http_req_failed: ['rate<0.01'],
  },
};

export default function () {
  // Simulasi warga acak 1..1000 tersebar merata ke 3 Physical Shards (12 Logical Shards)
  const id = ((__VU * 31 + __ITER) % 1000) + 1;
  const nik = '357801' + String(id).padStart(10, '0');

  // IP klien unik per VU agar setiap warga punya jatah rate limit Kong masing-masing
  const fakeIp = `10.10.${Math.floor(__VU / 250)}.${(__VU % 250) + 1}`;
  const headers = {
    'X-Forwarded-For': fakeIp,
    'Content-Type': 'application/json',
  };

  const roll = Math.random();
  if (roll < 0.55) {
    const res = http.get(`${BASE_URL}/api/kependudukan/${nik}`, { headers });
    check(res, { 'kep status 200': (r) => r.status === 200 });
  } else if (roll < 0.85) {
    const res = http.get(`${BASE_URL}/api/pajak/tagihan/${nik}`, { headers });
    check(res, { 'pajak tagihan 200': (r) => r.status === 200 });
  } else {
    const res = http.get(`${BASE_URL}/`, { headers });
    check(res, { 'cdn home 200': (r) => r.status === 200 });
  }

  sleep(parseFloat(__ENV.THINK_TIME || '0.5'));
}
