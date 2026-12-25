const assert = require('node:assert/strict');
const { test } = require('node:test');
const { request } = require('./helpers/api');

for (const [name, body] of [
  ['không có nội dung yêu cầu', undefined],
  ['thiếu mật khẩu', { TenDangNhap: 'quanly01' }],
  ['tên đăng nhập chỉ có khoảng trắng', { TenDangNhap: '  ', MatKhau: 'abc' }],
  ['mật khẩu dạng số', { TenDangNhap: 'quanly01', MatKhau: 123456 }],
]) {
  test(`Đăng nhập trả về 400 khi ${name}`, async () => {
    const result = await request('/auth/login', { method: 'POST', body });
    assert.equal(result.status, 400);
    assert.equal(result.body.success, false);
    assert.equal(result.body.token, undefined);
  });
}

test('Mật khẩu sai trả về 401 và không cấp token', async () => {
  const { status, body } = await request('/auth/login', {
    method: 'POST',
    body: { TenDangNhap: 'quanly01', MatKhau: 'sai-mat-khau' },
  });
  assert.equal(status, 401);
  assert.equal(body.token, undefined);
});
