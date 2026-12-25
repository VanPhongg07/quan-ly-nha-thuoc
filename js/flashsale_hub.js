(function () {
  const pathname = window.location.pathname.replace(/\\/g, "/");
  const rootPrefix = pathname.includes("/pages/") ? "../" : "./";

  const SLOTS = [
    { id: "s1", label: "08:00 - 22:00, 23/12", targetIso: "2026-12-23T08:00:00+07:00" },
    { id: "s2", label: "08:00 - 22:00, 24/12", targetIso: "2026-12-24T08:00:00+07:00" },
    { id: "s3", label: "08:00 - 22:00, 25/12", targetIso: "2026-12-25T08:00:00+07:00" },
    { id: "s4", label: "08:00 - 22:00, 26/12", targetIso: "2026-12-26T08:00:00+07:00" },
    { id: "s5", label: "08:00 - 22:00, 27/12", targetIso: "2026-12-27T08:00:00+07:00" },
  ];

  const FALLBACK_DEALS = [
    { id: "TH001", origin: "Pháp", discount: "-15%", name: "Gel tắm gội trẻ em Mustela Gentle Cleansing Gel Lavant", price: 284000, oldPrice: 335000 },
    { id: "TH002", origin: "Nhật Bản", discount: "-20%", name: "Mặt nạ dưỡng sáng da - trị nám Transino Brightening Facial", price: 472000, oldPrice: 590000 },
    { id: "TH003", origin: "Nhật Bản", discount: "-18%", name: "Kem chống nắng nâng tông Senka Perfect UV Essence A SPF50+", price: 183000, oldPrice: 224000 },
    { id: "TH004", origin: "Hàn Quốc", discount: "-25%", name: "Mặt nạ cấp ẩm, dưỡng sáng da cho da mụn Banobagi Stem Cell", price: 210000, oldPrice: 280000 },
    { id: "TH005", origin: "Hàn Quốc", discount: "-25%", name: "Mặt nạ dưỡng ẩm Banobagi Stem Cell Vitamin Mask", price: 210000, oldPrice: 280000 },
    { id: "TH006", origin: "Việt Nam", discount: "-12%", name: "Paracetamol 500mg hỗ trợ giảm đau hạ sốt hộp 10 vỉ", price: 22000, oldPrice: 25000 },
  ];

  const formatVnd = (n) => `${Number(n || 0).toLocaleString("vi-VN")}đ`;

  function getSlotStatus(targetIso, isActive) {
    const now = Date.now();
    const target = new Date(targetIso).getTime();
    if (now >= target && isActive) return "Đang diễn ra";
    if (now >= target) return "Đã mở bán";
    return "Sắp diễn ra";
  }

  function renderCategories(host) {
    const cats = [
      { icon: "💊", text: "Cần mua thuốc", href: `${rootPrefix}pos.html` },
      { icon: "👩‍⚕️", text: "Tư vấn với Dược Sĩ", action: "ai" },
      { icon: "🧾", text: "Đơn của tôi", href: `${rootPrefix}pages/ban_hang.html` },
      { icon: "📍", text: "Tìm nhà thuốc", href: `${rootPrefix}pages/nha_cung_cap.html` },
      { icon: "💉", text: "Tiêm Vắc xin", href: `${rootPrefix}pages/canh_bao.html?tab=vaccine` },
      { icon: "🛡️", text: "Tra thuốc chính hãng", href: `${rootPrefix}pages/thuoc.html` },
    ];

    host.innerHTML = cats
      .map((c) =>
        c.action === "ai"
          ? `<a href="#" class="hub-cat-card" data-open-ai="1"><span class="hub-cat-icon">${c.icon}</span><span>${c.text}</span></a>`
          : `<a href="${c.href}" class="hub-cat-card"><span class="hub-cat-icon">${c.icon}</span><span>${c.text}</span></a>`
      )
      .join("");

    host.querySelectorAll("[data-open-ai]").forEach((el) => {
      el.addEventListener("click", (e) => {
        e.preventDefault();
        if (typeof window.openAiChat === "function") window.openAiChat();
      });
    });
  }

  async function loadDeals() {
    const token = localStorage.getItem("access_token") || localStorage.getItem("token") || "";
    const apiBase = (window.CONFIG && window.CONFIG.API_BASE_URL) || "http://127.0.0.1:8000/api";
    if (!token) return FALLBACK_DEALS;

    try {
      const res = await fetch(`${apiBase}/thuoc/`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) return FALLBACK_DEALS;
      const payload = await res.json();
      const rows = Array.isArray(payload) ? payload : payload.items || payload.data || [];
      if (!rows.length) return FALLBACK_DEALS;

      return rows.map((r, i) => {
        const price = Number(r.GiaBan ?? r.gia_ban ?? 50000);
        const oldPrice = Number(r.GiaNiemYet ?? Math.round(price * 1.2));
        const pct = oldPrice > price ? `-${Math.round(((oldPrice - price) / oldPrice) * 100)}%` : "-10%";
        return {
          id: r.MaThuoc || r.ma_thuoc || `TH${i + 1}`,
          origin: r.XuatXu || r.xuat_xu || "Chính hãng",
          discount: pct,
          name: r.TenThuoc || r.ten_thuoc || "Sản phẩm nhà thuốc",
          price,
          oldPrice,
        };
      });
    } catch {
      return FALLBACK_DEALS;
    }
  }

  function renderFlashsale(host, deals) {
    let activeSlotIdx = 0;

    host.innerHTML = `
      <section class="flashsale-section" id="flashsale-section">
        <div class="flashsale-top">
          <h2 class="flashsale-title">FLASHSALE GIÁ TỐT</h2>
          <a href="${rootPrefix}pages/thuoc.html?promo=flashsale" class="flashsale-more">Xem thêm &gt;</a>
        </div>
        <div class="flashsale-slots" id="flashsale-slots"></div>
        <div class="countdown-row">
          <span id="countdown-label">Bắt đầu sau</span>
          <span class="cd-box" id="cd-h">00</span> :
          <span class="cd-box" id="cd-m">00</span> :
          <span class="cd-box" id="cd-s">00</span>
        </div>
        <div class="carousel-wrap">
          <div class="flashsale-track" id="flashsale-track"></div>
          <button type="button" class="carousel-next" id="flashsale-next" aria-label="Xem tiếp">&rsaquo;</button>
        </div>
      </section>
    `;

    const slotsEl = host.querySelector("#flashsale-slots");
    const trackEl = host.querySelector("#flashsale-track");
    const cdLabel = host.querySelector("#countdown-label");
    const cdH = host.querySelector("#cd-h");
    const cdM = host.querySelector("#cd-m");
    const cdS = host.querySelector("#cd-s");

    function drawSlots() {
      slotsEl.innerHTML = SLOTS.map(
        (s, idx) => `
          <button type="button" class="slot-btn ${idx === activeSlotIdx ? "is-active" : ""}" data-idx="${idx}">
            <span class="slot-time">${s.label}</span>
            <span class="slot-status">${getSlotStatus(s.targetIso, idx === activeSlotIdx)}</span>
          </button>
        `
      ).join("");

      slotsEl.querySelectorAll(".slot-btn").forEach((btn) => {
        btn.addEventListener("click", () => {
          activeSlotIdx = Number(btn.dataset.idx);
          drawSlots();
          tickCountdown();
        });
      });
    }

    function drawDeals() {
      trackEl.innerHTML = deals
        .map(
          (d) => `
            <article class="deal-card">
              <div class="deal-media">
                <span class="deal-origin">${d.origin}</span>
                <span class="deal-discount">${d.discount}</span>
                <div style="font-size:42px;">💊</div>
              </div>
              <div class="deal-ribbon">FLASHSALE • DEAL CỰC HOT</div>
              <div class="deal-body">
                <h3 class="deal-name">${d.name}</h3>
                <div class="deal-price">${formatVnd(d.price)} / Hộp</div>
                <div class="deal-price-old">${formatVnd(d.oldPrice)}</div>
                <div class="deal-actions">
                  <button type="button" class="deal-btn" data-add-pos="${d.id}">Chọn mua</button>
                </div>
              </div>
            </article>
          `
        )
        .join("");

      trackEl.querySelectorAll("[data-add-pos]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const code = btn.dataset.addPos;
          localStorage.setItem("qlnt_selected_sku", code);
          window.location.href = `${rootPrefix}pos.html?sku=${encodeURIComponent(code)}`;
        });
      });
    }

    function tickCountdown() {
      const slot = SLOTS[activeSlotIdx];
      const diff = new Date(slot.targetIso).getTime() - Date.now();
      if (diff <= 0) {
        cdLabel.textContent = "Đang mở bán";
        cdH.textContent = "00";
        cdM.textContent = "00";
        cdS.textContent = "00";
        return;
      }
      cdLabel.textContent = "Bắt đầu sau";
      const totalSec = Math.floor(diff / 1000);
      const h = String(Math.floor(totalSec / 3600)).padStart(2, "0");
      const m = String(Math.floor((totalSec % 3600) / 60)).padStart(2, "0");
      const s = String(totalSec % 60).padStart(2, "0");
      cdH.textContent = h;
      cdM.textContent = m;
      cdS.textContent = s;
    }

    drawSlots();
    drawDeals();
    tickCountdown();
    setInterval(tickCountdown, 1000);

    host.querySelector("#flashsale-next").addEventListener("click", () => {
      trackEl.scrollBy({ left: trackEl.clientWidth * 0.75, behavior: "smooth" });
    });
  }

  function mountScrollTop() {
    if (document.getElementById("qlnt-floating-stack")) return;
    const stack = document.createElement("div");
    stack.id = "qlnt-floating-stack";
    stack.className = "floating-stack";

    const topBtn = document.createElement("button");
    topBtn.type = "button";
    topBtn.className = "scroll-top-btn";
    topBtn.title = "Lên đầu trang";
    topBtn.textContent = "↑";
    topBtn.addEventListener("click", () => window.scrollTo({ top: 0, behavior: "smooth" }));

    stack.appendChild(topBtn);
    document.body.appendChild(stack);

    // Đẩy nút Tư vấn AI (nếu đã mount) nằm ngay trên nút ↑
    const fab = document.getElementById("ai-chat-fab");
    if (fab) {
      fab.style.right = "18px";
      fab.style.bottom = "74px";
    }
  }

  document.addEventListener("DOMContentLoaded", async () => {
    const catHost = document.getElementById("qlnt-categories");
    if (catHost) renderCategories(catHost);

    const saleHost = document.getElementById("qlnt-flashsale");
    if (saleHost) {
      const deals = await loadDeals();
      renderFlashsale(saleHost, deals);
    }

    mountScrollTop();
  });
})();