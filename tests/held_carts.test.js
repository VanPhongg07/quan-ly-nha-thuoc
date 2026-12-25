// node --test tests/held_carts.test.js (Node 18+)
const test = require("node:test");
const assert = require("node:assert/strict");
const { createStore, preview, limit } = require("../src/frontend/js/held_carts");

const item = { ma: "A", ten: "Sản phẩm A", gia: 10000, dvt: "Hộp", so_luong: 3 };
const stock = (n) => (_, qty) => ({ shortage: Math.max(0, qty - n) });
const find = () => item;

function memory() {
  const data = new Map();
  return {
    getItem: key => data.get(key) ?? null,
    setItem: (key, text) => data.set(key, text),
    removeItem: key => data.delete(key)
  };
}

function fixture(cart = [item]) {
  const tab = memory(), local = memory();
  local.setItem("cart", JSON.stringify(cart));
  return { tab, local, store: createStore(tab, local, "cart"), cart };
}

test("Tách giỏ mới nhất lên đầu, không lưu tên người mua hay ghi chú", () => {
  const {store, local, tab, cart} = fixture([{ ...item, phone: "test", note: "private" }]);
  store.hold(cart);
  assert.equal(local.getItem("cart"), "[]");
  assert.deepEqual(createStore(tab, local, "cart").list()[0].lines, [item]);
  assert.deepEqual(createStore(memory(), local, "cart").list(), []);
  for (let i = 1; i < limit; i++) {
    local.setItem("cart", JSON.stringify([item]));
    store.hold([item]);
  }
  assert.equal(store.list()[0].id, limit);
  local.setItem("cart", JSON.stringify([item]));
  assert.throws(() => store.hold([item]), /đủ 8/);
  assert.equal(store.list().length, limit);
  assert.deepEqual(JSON.parse(local.getItem("cart")), [item]);
});

test("Giá và lượng hợp lệ được xét lại cả khi xem trước và xác nhận", () => {
  const {store, cart, local} = fixture();
  const id = store.hold(cart);
  const draft = store.list()[0];
  const current = () => ({...item, gia:11000});
  const plan = preview(draft, current, stock(2));
  assert.equal(plan.total, 22000);
  assert.equal(plan.details[0].changed, true);
  assert.throws(() => store.resume(id, [], current, stock(1), plan), /đã đổi/);
  assert.throws(() => store.resume(id, [item], current, stock(2), plan), /giỏ hiện tại/);
  assert.deepEqual(store.list(), [draft]);
  assert.equal(local.getItem("cart"), "[]");
  const ready = store.resume(id, [], current, stock(2), plan);
  assert.deepEqual(ready, [{...item, gia:11000, so_luong:2}]);
  assert.deepEqual(store.list()[0].lines, [{...item, so_luong:1}]);
  assert.deepEqual(JSON.parse(local.getItem("cart")), ready);
});

test("Hàng ẩn, đổi đơn vị, hết hạn hoặc hết tồn không thể tự chuyển vào giỏ", () => {
  const {store, cart} = fixture();
  const id = store.hold(cart);
  const draft = store.list()[0];
  for (const [lookup, lots] of [[() => null, stock(3)], [() => ({ ...item, dvt:"Vỉ" }), stock(3)], [find, stock(0)]]) {
    const plan = preview(draft, lookup, lots);
    assert.deepEqual(plan.remaining, cart);
    assert.deepEqual(plan.ready, []);
    assert.throws(() => store.resume(id, [], lookup, lots, plan));
    assert.deepEqual(store.list(), [draft]);
  }
});

test("Mở giỏ một lần, không ghi đè giỏ đang được sửa bên tab khác", () => {
  const {store, local, cart} = fixture();
  const id = store.hold(cart);
  const plan = preview(store.list()[0], find, stock(8));
  local.setItem("cart", JSON.stringify([item]));
  assert.throws(() => store.resume(id, [], find, stock(8), plan), /tab khác/);
  assert.equal(store.list().length, 1);
  local.setItem("cart", "[]");
  assert.deepEqual(store.resume(id, [], find, stock(8), plan), cart);
  assert.throws(() => store.resume(id, [], find, stock(8), plan), /không còn/);
  assert.deepEqual(store.list(), []);
});

test("Lỗi ghi ở từng kho đều không làm mất giỏ", () => {
  const {store, cart, tab, local} = fixture();
  const fail = () => { throw new Error("quota"); };
  const write = tab.setItem;
  tab.setItem = fail;
  assert.throws(() => store.hold(cart), /quota/);
  assert.deepEqual(JSON.parse(local.getItem("cart")), cart);
  tab.setItem = write;
  const save = local.setItem;
  local.setItem = fail;
  assert.throws(() => store.hold(cart), /quota/);
  assert.deepEqual(store.list(), []);
  local.setItem = save;
  const id = store.hold(cart);
  const plan = preview(store.list()[0], find, stock(8));
  local.setItem = fail;
  assert.throws(() => store.resume(id, [], find, stock(8), plan), /quota/);
  assert.deepEqual(store.list()[0].lines, cart);
  assert.equal(local.getItem("cart"), "[]");
});

test("Chặn dữ liệu sai, xóa giỏ tạm không xóa hàng đang bán", () => {
  const {store, cart, local} = fixture();
  for (const bad of [[], [item, item], [{...item, gia:-1}], [{...item, so_luong:1.5}]]) {
    assert.throws(() => store.hold(bad));
  }
  const id = store.hold(cart);
  local.setItem("cart", JSON.stringify(cart));
  store.discard(id);
  assert.equal(store.list().length, 0);
  store.hold(cart);
  store.clear();
  assert.deepEqual(store.list(), []);
});
