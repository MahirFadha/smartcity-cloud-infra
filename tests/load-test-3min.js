import http from 'k6/http';
import { check, sleep } from 'k6';

const BASE_URL = __ENV.BASE_URL || 'http://waf';
const THINK_TIME = parseFloat(__ENV.THINK_TIME || '3.5');

// Profil bertahap sesuai target Pertemuan 11: 10 -> 100 -> 500 -> 1000 VU dalam tepat 3 menit (180 detik)
export const options = {
  stages: [
    { duration: '30s', target: 10 },
    { duration: '30s', target: 100 },
    { duration: '45s', target: 500 },
    { duration: '45s', target: 1000 },
    { duration: '20s', target: 1000 },
    { duration: '10s', target: 0 },
  ],
  thresholds: {
    http_req_duration: ['p(95)<200'],
    http_req_failed: ['rate<0.01'],
  },
};

export default function () {
  const id = ((__VU * 31 + __ITER) % 1000) + 1;
  const nik = '357801' + String(id).padStart(10, '0');
  const fakeIp = `10.20.${Math.floor(__VU / 250)}.${(__VU % 250) + 1}`;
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

  sleep(THINK_TIME);
}
