const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { test } = require('node:test');
const vm = require('node:vm');

const CLIENT_PATH = path.resolve(__dirname, '..', 'src', 'frontend', 'js', 'fefo_pos_client.js');
const CLIENT_SOURCE = fs.readFileSync(CLIENT_PATH, 'utf8');

function createHarness({ fetchImpl } = {}) {
  const store = new Map();
  const localStorage = {
    getItem: (k) => (store.has(k) ? store.get(k) : null),
    setItem: (k, v) => {
      store.set(String(k), String(v));
    },
    removeItem: (k) => {
      store.delete(k);
    },
    clear: () => store.clear(),
  };
  const window = {
    CONFIG: { API_BASE_URL: 'http://127.0.0.1:8000/api' },
  };
  const context = vm.createContext({
    window,
    localStorage,
    URLSearchParams,
    fetch: fetchImpl || (async () => ({ ok: true, status: 200, json: async () => ({}) })),
    console,
  });
  vm.runInContext(CLIENT_SOURCE, context, { filename: CLIENT_PATH });
  return { api: window.QLNT_FEFO, localStorage, store };
}

function clone(value) {
  return JSON.parse(JSON.stringify(value));
}

test('loadCart recovers cleanly from invalid JSON and non-array values', () => {
  const { api, localStorage } = createHarness();
  localStorage.setItem(api.CART_STORAGE_KEY, '{not-valid-json');
  assert.deepEqual(clone(api.loadCart()), []);
  localStorage.setItem(api.CART_STORAGE_KEY, JSON.stringify({ MaThuoc: 1 }));
  assert.deepEqual(clone(api.loadCart()), []);
});

test('saveCart/loadCart sanitize invalid entries and merge duplicate MaThuoc', () => {
  const { api } = createHarness();
  api.saveCart([
    { MaThuoc: 1, TenThuoc: 'Paracetamol', DonViTinh: 'Viên', DonGia: 2000, SoLuong: 3 },
    { MaThuoc: 1, TenThuoc: 'Paracetamol', DonViTinh: 'Viên', DonGia: 2000, SoLuong: 2 },
    { MaThuoc: -5, TenThuoc: 'Invalid ID', DonGia: 1000, SoLuong: 1 },
    { MaThuoc: 2, TenThuoc: 'Zero qty', DonGia: 1000, SoLuong: 0 },
    { MaThuoc: 'TH001', TenThuoc: 'Non-numeric', DonGia: 1000, SoLuong: 1 },
  ]);
  const loaded = api.loadCart();
  assert.equal(loaded.length, 1);
  assert.equal(loaded[0].MaThuoc, 1);
  assert.equal(loaded[0].SoLuong, 5);
  assert.equal(api.getCartCount(loaded), 5);
  assert.equal(api.getCartTotal(loaded), 10000);
});

test('addCartItem, updateCartItemQty, and removeCartItem manage cart immutably', () => {
  const { api } = createHarness();
  let cart = [];
  cart = api.addCartItem(cart, { MaThuoc: 10, TenThuoc: 'Amoxicillin', DonViTinh: 'Viên', DonGia: 5000, SoLuong: 2, LaThuocKeDon: true });
  cart = api.addCartItem(cart, { MaThuoc: 10, TenThuoc: 'Amoxicillin', DonViTinh: 'Viên', DonGia: 5500, SoLuong: 1, LaThuocKeDon: true });
  assert.equal(cart.length, 1);
  assert.equal(cart[0].SoLuong, 3);
  assert.equal(cart[0].DonGia, 5500);
  assert.equal(cart[0].LaThuocKeDon, true);

  cart = api.updateCartItemQty(cart, 10, 4);
  assert.equal(cart[0].SoLuong, 4);
  assert.equal(api.getCartTotal(cart), 22000);

  cart = api.updateCartItemQty(cart, 10, 0);
  assert.deepEqual(clone(cart), []);

  cart = api.addCartItem(cart, { MaThuoc: 7, TenThuoc: 'Vitamin C', DonGia: 3000, SoLuong: 1 });
  cart = api.removeCartItem(cart, 7);
  assert.deepEqual(clone(cart), []);
});

test('cart meta draft persists and clears properly', () => {
  const { api } = createHarness();
  api.saveCartMeta({
    khachHang: { MaKH: 9, HoTen: 'Nguyễn An', SoDienThoai: '0905123456' },
    thongTinDonBacSi: 'BS. Bình - #RX99',
    ghiChu: 'Uống sau ăn',
  });
  const loaded = api.loadCartMeta();
  assert.equal(loaded.khachHang.MaKH, 9);
  assert.equal(loaded.thongTinDonBacSi, 'BS. Bình - #RX99');
  assert.equal(loaded.ghiChu, 'Uống sau ăn');

  api.clearCartMeta();
  assert.deepEqual(clone(api.loadCartMeta()), { khachHang: null, thongTinDonBacSi: '', ghiChu: '' });
});

test('checkout validates empty cart and non-numeric ids, and maps valid payload', async () => {
  let captured = null;
  const { api, localStorage } = createHarness({
    fetchImpl: async (url, options) => {
      captured = { url, options, body: JSON.parse(options.body) };
      return {
        ok: true,
        status: 201,
        json: async () => ({ MaHD: 42, TongTien: 10000 }),
      };
    },
  });
  localStorage.setItem('token', 'jwt-test-token');

  await assert.rejects(() => api.checkout([]), /trống/);
  await assert.rejects(() => api.checkout([{ ma_thuoc: 'TH001', so_luong: 1 }]), /số nguyên dương/);
  await assert.rejects(() => api.checkout([{ MaThuoc: 1, SoLuongBan: 0 }]), /lớn hơn 0/);

  const res = await api.checkout(
    [{ MaThuoc: 1, SoLuong: 2 }],
    { maKhachHang: 5, thongTinDonBacSi: 'BS. A', ghiChu: 'POS test' }
  );
  assert.equal(res.ma_hoa_don, 42);
  assert.equal(captured.url, 'http://127.0.0.1:8000/api/ban-hang/hoa-don');
  assert.equal(captured.options.headers.Authorization, 'Bearer jwt-test-token');
  assert.deepEqual(clone(captured.body), {
    MaKH: 5,
    ThongTinDonBacSi: 'BS. A',
    GhiChu: 'POS test',
    items: [{ MaThuoc: 1, SoLuongBan: 2, DonGiaBan: null }],
  });
});

test('getInvoices encodes filter query params cleanly', async () => {
  let seenUrl = '';
  const { api } = createHarness({
    fetchImpl: async (url) => {
      seenUrl = url;
      return { ok: true, status: 200, json: async () => [] };
    },
  });
  await api.getInvoices({
    limit: 20,
    tu_ngay: '2026-12-01',
    den_ngay: '2026-12-26',
    tu_khoa: 'Panadol',
  });
  assert.equal(
    seenUrl,
    'http://127.0.0.1:8000/api/ban-hang/hoa-don?limit=20&tu_ngay=2026-12-01&den_ngay=2026-12-26&tu_khoa=Panadol'
  );
});
