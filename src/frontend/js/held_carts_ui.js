// Dùng chung cho trang chủ và trang bán hàng. Không sao chép quy tắc tính lô của quầy.
(function () {
  "use strict";

  function mount({ root, keys, getCart, setCart, findProduct, previewFefo, money }) {
    const modal = root.closest("#cartModal");
    const checkout = modal.querySelector("#cartCheckoutForm");
    root.innerHTML = `
      <div class="d-flex flex-wrap align-items-center gap-2">
        <button type="button" class="btn btn-sm btn-primary fw-semibold" id="holdCart">Lưu giỏ tạm</button>
        <button type="button" class="btn btn-sm btn-outline-primary" id="toggleHeld"
                aria-expanded="false" aria-controls="heldList">Giỏ đã lưu (0)</button>
      </div>
      <div id="heldStatus" role="status" class="small mt-2"></div>
      <div id="heldList" class="mt-2" hidden></div>
      <p class="small text-secondary mb-0 mt-2">Giỏ tạm chỉ lưu sản phẩm trong phiên tab này, không giữ hàng trong kho.
        Khi chuyển giỏ, thông tin người mua sẽ được xóa.</p>`;
    const save = root.querySelector("#holdCart");
    const toggle = root.querySelector("#toggleHeld");
    const list = root.querySelector("#heldList");
    const status = root.querySelector("#heldStatus");
    const store = () => HeldCarts.createStore(sessionStorage, localStorage, keys.CART);
    const message = (text, error = false) => {
      status.textContent = text;
      status.className = "small mt-2 " + (error ? "text-danger" : "text-success");
    };
    const setExpanded = open => {
      list.hidden = !open;
      toggle.setAttribute("aria-expanded", String(open));
    };

    function button(label, style, handler) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "btn btn-sm " + style;
      btn.textContent = label;
      btn.onclick = () => {
        try { handler(); }
        catch (error) { refresh(); explain(error); }
      };
      return btn;
    }

    function explain(error) {
      const msg = error instanceof DOMException ? "Không thể lưu trên trình duyệt. Hãy kiểm tra bộ nhớ phiên."
        : error instanceof SyntaxError ? "Không đọc được dữ liệu giỏ tạm." : error.message;
      message(msg, true);
    }

    function changeCart(next) {
      checkout.reset();
      setCart(next);
      modal.querySelector(".modal-body").scrollTop = 0;
      toggle.focus({preventScroll:true});
    }

    function renderDraft(draft) {
      const plan = HeldCarts.preview(draft, findProduct, previewFefo);
      const card = document.createElement("section");
      card.className = "border rounded-3 bg-white p-3 mb-2 small text-break";
      const title = document.createElement("h6");
      title.className = "fw-bold text-primary";
      title.textContent = "Giỏ #" + draft.id + " · " + new Date(draft.at).toLocaleString("vi-VN");
      card.append(title);
      for (const row of plan.details) {
        const line = document.createElement("div");
        line.className = "border-bottom py-2";
        const label = document.createElement("div");
        label.textContent = row.ten + " × " + row.so_luong + " " + row.dvt;
        const price = document.createElement("small");
        price.className = row.shortage || row.changed ? "text-danger" : "text-secondary";
        price.textContent = row.ma + " · " + (!row.available ? "Không còn trong danh mục hoặc đã đổi quy cách"
          : (row.changed ? "Giá đổi từ " + money(row.gia) + " sang " : "") + money(row.price) +
            (row.shortage ? " · Có thể lấy " + row.take + ", thiếu " + row.shortage : ""));
        line.append(label, price);
        card.append(line);
      }
      const subtotal = document.createElement("strong");
      subtotal.className = "d-block my-2";
      subtotal.textContent = "Có thể bán: " + money(plan.total);
      const actions = document.createElement("div");
      actions.className = "d-flex flex-wrap gap-2 align-items-center";
      const resume = button(plan.remaining.length ? "Mở phần đủ hàng" : "Mở lại giỏ", "btn-success", () => {
        const next = store().resume(draft.id, getCart(), findProduct, previewFefo, plan);
        changeCart(next);
        setExpanded(false);
        message("Đã mở giỏ #" + draft.id + (plan.remaining.length ? ". Phần còn thiếu vẫn ở giỏ tạm." : ". Kiểm tra lại trước khi chốt đơn."));
      });
      resume.disabled = !!getCart().length || !plan.ready.length;
      const remove = button("Xóa giỏ tạm", "btn-outline-danger", () => {
        if (!confirm("Xóa giỏ tạm #" + draft.id + "? Giỏ đang bán sẽ được giữ nguyên.")) return;
        store().discard(draft.id);
        refresh();
        message("Đã xóa giỏ tạm #" + draft.id + ".");
        toggle.focus();
      });
      actions.append(resume, remove);
      card.append(subtotal, actions);
      if (plan.remaining.length) {
        const warning = document.createElement("div");
        warning.className = "mt-2 text-secondary";
        warning.textContent = plan.ready.length ? "Phần thiếu sẽ được giữ lại trong giỏ tạm." : "Chưa có sản phẩm nào đủ điều kiện bán.";
        card.append(warning);
      }
      return card;
    }

    function refresh() {
      list.replaceChildren();
      const occupied = getCart().length > 0;
      try {
        const all = store().list();
        toggle.textContent = "Giỏ đã lưu (" + all.length + ")";
        save.disabled = !occupied || all.length >= HeldCarts.limit;
        if (all.length === HeldCarts.limit) setExpanded(true);
        if (!all.length) list.textContent = "Chưa có giỏ tạm trong tab này.";
        if (all.length && occupied) {
          const hint = document.createElement("p");
          hint.className = "small text-primary my-2";
          hint.textContent = save.disabled ? "Đã đủ 8 giỏ tạm. Xóa một giỏ để lưu tiếp."
            : "Lưu hoặc thanh toán giỏ hiện tại trước khi mở giỏ khác.";
          list.append(hint);
        }
        if (!list.hidden) all.forEach(d => list.append(renderDraft(d)));
      } catch (error) {
        save.disabled = true;
        toggle.textContent = "Giỏ tạm bị lỗi";
        setExpanded(true);
        explain(error);
        list.append(button("Xóa dữ liệu giỏ tạm bị lỗi", "btn-outline-danger", () => {
          if (confirm("Xóa tất cả giỏ tạm trong tab? Giỏ đang bán không thay đổi.")) {
            store().clear();
            refresh();
            message("Đã đặt lại danh sách.");
          }
        }));
      }
    }

    save.onclick = () => {
      if (save.disabled) return;
      if (!confirm("Lưu tạm các sản phẩm rồi làm trống giỏ đang bán? Tên, số điện thoại và ghi chú sẽ được xóa khỏi biểu mẫu.")) return;
      try {
        const id = store().hold(getCart());
        changeCart([]);
        setExpanded(true);
        refresh();
        message("Đã lưu giỏ #" + id + ". Bạn có thể tiếp tục bán cho khách khác.");
      } catch (error) { explain(error); }
    };
    toggle.onclick = () => { setExpanded(list.hidden); refresh(); };
    modal.addEventListener("show.bs.modal", () => {
      message("");
      setExpanded(!getCart().length);
      refresh();
    });
    function clear() {
      try { store().clear(); } catch (error) { explain(error); }
      list.replaceChildren();
      checkout.reset();
      message("");
      setExpanded(false);
      refresh();
    }
    return { refresh, clear };
  }

  window.HeldCartsUI = { mount };
})();
