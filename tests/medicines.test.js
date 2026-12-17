const assert = require('node:assert/strict');
const { test } = require('node:test');
const { request, login } = require('./helpers/api');

function createMedicine(token, overrides = {}) {
  return request('/medicines', {
    method: 'POST',
    token,
    body: {
      TenThuoc: 'Thuốc mẫu',
      GiaBan: 15000,
      NgaySanXuat: '2024-02-29',
      HanSuDung: '2028-02-29',
      ...overrides,
    },
  });
}

test('Xóa rồi thêm thuốc không làm trùng mã hoặc xóa nhầm thuốc', async () => {
  const token = await login('quanly01');
  const remove = (id) => request(`/medicines/${id}`, { method: 'DELETE', token });

  const first = await createMedicine(token, { TenThuoc: 'Thuốc A' });
  const second = await createMedicine(token, { TenThuoc: 'Thuốc B' });
  assert.equal(first.status, 201);
  assert.equal(second.status, 201);
  assert.equal((await remove(first.body.data.MaThuoc)).status, 200);

  const third = await createMedicine(token, { TenThuoc: 'Thuốc C' });
  assert.equal(third.status, 201);
  assert.notEqual(third.body.data.MaThuoc, second.body.data.MaThuoc);
  const removed = await remove(third.body.data.MaThuoc);
  assert.equal(removed.body.data.TenThuoc, 'Thuốc C');
  assert.equal((await remove(third.body.data.MaThuoc)).status, 404);
  assert.equal((await remove(second.body.data.MaThuoc)).body.data.TenThuoc, 'Thuốc B');
});

test('Thủ kho có thể nhập ngày nhuận hợp lệ', async () => {
  const token = await login('thukho01');
  const { status, body } = await createMedicine(token);
  assert.equal(status, 201);
  assert.equal(body.data.NgaySanXuat, '2024-02-29');
  assert.equal(body.data.HanSuDung, '2028-02-29');
});

for (const [field, value] of [
  ['NgaySanXuat', ''],
  ['NgaySanXuat', ['2024-02-29']],
  ['NgaySanXuat', '2025-02-29'],
  ['NgaySanXuat', '2025-02'],
  ['HanSuDung', '2028-04-31'],
  ['HanSuDung', '2028-02-29T00:00:00Z'],
  ['HanSuDung', '2024-02-29'],
  ['HanSuDung', '2024-02-28'],
]) {
  test(`Từ chối ${field} không hợp lệ: ${JSON.stringify(value)}`, async () => {
    const token = await login('thukho01');
    const { status, body } = await createMedicine(token, { [field]: value });
    assert.equal(status, 400);
    assert.deepEqual(body.errors.map((error) => error.field), [field]);
  });
}
