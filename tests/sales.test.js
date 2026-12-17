const assert = require('node:assert/strict');
const { test } = require('node:test');
const { request, login } = require('./helpers/api');

const order = {
  HoTenKhachHang: '  Khách mẫu  ',
  SoDienThoai: '  0901234567  ',
  DanhSachThuoc: [{ MaThuoc: 1, SoLuong: 2 }],
};

test('Đơn hợp lệ lưu đúng tên khách và giữ số 0 đầu số điện thoại', async () => {
  const token = await login('duocsi01');
  const { status, body } = await request('/sales/orders', { method: 'POST', token, body: order });
  assert.equal(status, 201);
  assert.equal(body.data.KhachHang.HoTenKhachHang, 'Khách mẫu');
  assert.equal(body.data.KhachHang.SoDienThoai, '0901234567');
  assert.equal(body.data.DuocSi, 'duocsi01');
});

for (const [field, value] of [
  ['HoTenKhachHang', '   '],
  ['HoTenKhachHang', { ten: 'Khách mẫu' }],
  ['SoDienThoai', ['0901234567']],
  ['SoDienThoai', '090123456'],
  ['SoDienThoai', '1901234567'],
]) {
  test(`Không lưu khách hàng khi ${field} là ${JSON.stringify(value)}`, async () => {
    const token = await login('duocsi01');
    const before = await request('/sales/customers', { token });
    assert.equal(before.status, 200);
    const { status, body } = await request('/sales/orders', {
      method: 'POST',
      token,
      body: { ...order, [field]: value },
    });
    assert.equal(status, 400);
    assert.ok(body.errors.some((error) => error.field === field));
    const after = await request('/sales/customers', { token });
    assert.equal(after.status, 200);
    assert.deepEqual(after.body.data, before.body.data);
  });
}
