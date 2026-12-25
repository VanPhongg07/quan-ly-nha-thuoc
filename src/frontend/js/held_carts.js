// Giữ giỏ chỉ lưu các dòng hàng. Đơn bán và phân lô vẫn do màn hình thanh toán tạo.
(function () {
  "use strict";

  const key = "qlnt_held_carts.v1";
  const limit = 8;
  const invalid = "Giỏ tạm không hợp lệ. Không thay đổi giỏ đang bán.";
  const check = (ok, message = invalid) => {
    if (!ok) throw new Error(message);
  };

  function linesOf(cart) {
    check(Array.isArray(cart) && cart.length > 0, "Giỏ trống hoặc không hợp lệ.");
    const seen = new Set();
    return cart.map(({ ma, ten, dvt, gia, so_luong }) => {
      check(typeof ma === "string" && ma.trim() && !seen.has(ma));
      check(typeof ten === "string" && ten.trim() && typeof dvt === "string" && dvt.trim());
      check(Number.isSafeInteger(gia) && gia >= 0 && Number.isSafeInteger(so_luong) && so_luong > 0);
      check(Number.isSafeInteger(gia * so_luong));
      seen.add(ma);
      return { ma, ten, dvt, gia, so_luong };
    });
  }

  // Xem trước mà không trừ lô. Giá cũ chỉ dùng để đối chiếu.
  function preview(draft, findProduct, previewFefo) {
    const ready = [], remaining = [], details = [];
    let total = 0;
    for (const line of linesOf(draft.lines)) {
      const { ma, ten, dvt, gia, so_luong } = line;
      const p = findProduct(ma);
      const sameItem = p && p.ma === ma && p.ten === ten && (p.dvt || p.unit || "Hộp") === dvt;
      const price = sameItem ? Number(p.gia) : NaN;
      const available = Number.isSafeInteger(price) && price >= 0;
      const shortage = available ? previewFefo(ma, so_luong).shortage : so_luong;
      check(Number.isSafeInteger(shortage) && shortage >= 0 && shortage <= so_luong);
      const take = so_luong - shortage;
      if (take) ready.push({ ...line, so_luong: take, gia: price });
      if (shortage) remaining.push({ ...line, so_luong: shortage });
      total += take * (available ? price : 0);
      check(Number.isSafeInteger(total));
      details.push({ ...line, take, shortage, available, price, changed: available && price !== gia });
    }
    return { ready, remaining, details, total };
  }

  // Hai kho khác nhau: ghi giỏ tạm trước, hoàn tác nếu ghi giỏ bán thất bại.
  function createStore(tab, local, cartKey) {
    function list() {
      const raw = tab.getItem(key);
      if (raw === null) return [];
      const drafts = JSON.parse(raw);
      check(Array.isArray(drafts) && drafts.length <= limit);
      const ids = new Set();
      return drafts.map(({ id, at, lines }) => {
        check(Number.isSafeInteger(id) && id > 0 && !ids.has(id));
        check(Number.isSafeInteger(at) && at > 0 && at <= 8640000000000000);
        ids.add(id);
        return { id, at, lines: linesOf(lines) };
      });
    }

    function transfer(before, after, previousCart, nextCart) {
      const saved = JSON.parse(local.getItem(cartKey) ?? "[]");
      check(JSON.stringify(saved) === JSON.stringify(previousCart),
        "Giỏ đã thay đổi ở tab khác. Hãy tải lại trang để kiểm tra.");
      tab.setItem(key, JSON.stringify(after));
      try {
        local.setItem(cartKey, JSON.stringify(nextCart));
      } catch (error) {
        tab.setItem(key, JSON.stringify(before));
        throw error;
      }
    }

    function hold(cart) {
      const all = list();
      check(all.length < limit, "Đã đủ 8 giỏ tạm. Hãy mở hoặc xóa một giỏ trước.");
      const id = (all[0]?.id || 0) + 1;
      check(Number.isSafeInteger(id));
      const draft = { id, at: Date.now(), lines: linesOf(cart) };
      transfer(all, [draft, ...all], cart, []);
      return id;
    }

    function resume(id, cart, findProduct, previewFefo, viewed) {
      check(Array.isArray(cart) && !cart.length, "Hãy lưu hoặc thanh toán giỏ hiện tại trước.");
      const all = list();
      const draft = all.find(d => d.id === id);
      check(draft, "Giỏ tạm này không còn trong danh sách.");
      const plan = preview(draft, findProduct, previewFefo);
      check(JSON.stringify(plan) === JSON.stringify(viewed), "Giá hoặc tồn kho đã đổi. Hãy xem lại trước khi mở.");
      check(plan.ready.length, "Không còn mặt hàng đủ điều kiện bán.");
      const after = all.flatMap(d => {
        if (d.id !== id) return [d];
        return plan.remaining.length ? [{ ...d, lines: plan.remaining }] : [];
      });
      transfer(all, after, cart, plan.ready);
      return plan.ready;
    }

    function discard(id) {
      const all = list();
      check(all.some(d => d.id === id), "Không tìm thấy giỏ tạm.");
      tab.setItem(key, JSON.stringify(all.filter(d => d.id !== id)));
    }
    return { list, hold, resume, discard, clear: () => tab.removeItem(key) };
  }

  const api = { createStore, preview, limit };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else window.HeldCarts = api;
})();
