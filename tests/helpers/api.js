const assert = require('node:assert/strict');
const { randomBytes } = require('node:crypto');
const { once } = require('node:events');
const { before, after } = require('node:test');

// Cấu hình riêng cho tiến trình kiểm thử, trước khi mockDb tạo người dùng.
process.env.JWT_SECRET = randomBytes(32).toString('hex');
process.env.JWT_EXPIRES_IN = '1h';
process.env.BCRYPT_SALT_ROUNDS = '4';
const app = require('../../src/app');

let server;
let baseUrl;

before(async () => {
  server = app.listen(0, '127.0.0.1');
  await once(server, 'listening');
  baseUrl = `http://127.0.0.1:${server.address().port}/api`;
});

after(() => server.close());

async function request(path, { method = 'GET', token, body } = {}) {
  const headers = {};
  if (token) headers.Authorization = `Bearer ${token}`;
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  const response = await fetch(baseUrl + path, {
    method,
    headers,
    body: JSON.stringify(body),
  });
  return { status: response.status, body: await response.json() };
}

async function login(username) {
  const { status, body } = await request('/auth/login', {
    method: 'POST',
    body: { TenDangNhap: username, MatKhau: '123456' },
  });
  assert.equal(status, 200);
  assert.ok(body.token);
  return body.token;
}

module.exports = { request, login };
