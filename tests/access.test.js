const assert = require('node:assert/strict');
const { test } = require('node:test');
const { request, login } = require('./helpers/api');

test('Có thể kiểm tra trạng thái API khi chưa đăng nhập', async () => {
  const { status, body } = await request('/health');
  assert.equal(status, 200);
  assert.equal(body.status, 'OK');
});

test('Báo cáo lợi nhuận yêu cầu đăng nhập', async () => {
  const { status, body } = await request('/reports/profit');
  assert.equal(status, 401);
  assert.equal(body.success, false);
});

test('Quản lý được xem báo cáo lợi nhuận', async () => {
  const token = await login('quanly01');
  const { status, body } = await request('/reports/profit', { token });
  assert.equal(status, 200);
  assert.equal(body.data.loiNhuan, body.data.doanhThu - body.data.giaVon);
});

for (const username of ['thukho01', 'duocsi01']) {
  test(`${username} không được xem báo cáo lợi nhuận`, async () => {
    const token = await login(username);
    const { status, body } = await request('/reports/profit', { token });
    assert.equal(status, 403);
    assert.equal(body.success, false);
    assert.equal(body.data, undefined);
  });
}
