(function () {
  const DEFAULT_DETAIL = {
    origin: "Pháp",
    brand: "MUSTELA",
    rating: "0 đánh giá • 8 bình luận",
    units: ["Chai", "Hộp", "Tuýp"],
    promo: "Giảm ngay 20% áp dụng đến 31/12",
    breadcrumb: "Trang chủ / Chăm sóc cá nhân / Chăm sóc mẹ và bé",
    specs: {
      "Danh mục": "Chăm sóc & dược mỹ phẩm",
      "Quy cách": "Chai x 500ml",
      "Nhà sản xuất": "LABORATOIRES EXPANSCIENCE"
    },
    tabs: {
      "Mô tả sản phẩm": "Công thức dịu nhẹ, phù hợp sử dụng hằng ngày, kiểm soát lô & hạn dùng theo chuẩn GPP.",
      "Công dụng": "Hỗ trợ làm sạch, bảo vệ và chăm sóc sức khỏe an toàn cho cả gia đình.",
      "Cách dùng": "Dùng theo hướng dẫn trên bao bì hoặc theo tư vấn trực tiếp của dược sĩ tại quầy.",
      "Tác dụng phụ": "Chưa ghi nhận tác dụng phụ đáng kể. Ngưng sử dụng nếu có dấu hiệu kích ứng.",
      "Lưu ý": "Đọc kỹ hướng dẫn sử dụng trước khi dùng. Kiểm tra lô FEFO khi xuất kho.",
      "Bảo quản": "Nơi khô ráo, thoáng mát, tránh ánh nắng trực tiếp, để xa tầm tay trẻ em."
    }
  };

  let modalInstance = null;
  let currentProduct = null;
  let selectedUnit = "Chai";
  let qty = 1;
  let activeTab = "Mô tả sản phẩm";
  let largeText = false;

  function ensureModal() {
    if (document.getElementById("productDetailModal")) return;

    const html = `
      <div class="modal fade" id="productDetailModal" tabindex="-1" aria-hidden="true">
        <div class="modal-dialog modal-xl modal-dialog-scrollable modal-fullscreen-md-down">
          <div class="modal-content rounded-4 border-0">
            <div class="modal-header border-0 pb-0">
              <div class="pd-breadcrumb m-0" id="pdBreadcrumb"></div>
              <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
            </div>

            <div class="modal-body">
              <div class="pd-grid">
                <div>
                  <div class="pd-gallery-main" id="pdMainImage">Ảnh sản phẩm</div>
                  <div class="pd-thumbs" id="pdThumbs"></div>
                  <div class="small text-muted mt-2">Mẫu mã sản phẩm có thể thay đổi theo lô hàng</div>
                  <div class="pd-promises">
                    <div><b>Đổi trả 30 ngày</b><br>kể từ ngày mua</div>
                    <div><b>Miễn phí 100%</b><br>đổi thuốc</div>
                    <div><b>Miễn phí vận chuyển</b><br>theo chính sách</div>
                  </div>
                </div>

                <div>
                  <div class="small mb-1">
                    <span class="me-2" id="pdOrigin"></span>
                    <span>Thương hiệu: <b class="text-primary" id="pdBrand"></b></span>
                  </div>
                  <h2 class="h4 fw-bold mb-1" id="pdName"></h2>
                  <div class="small text-muted mb-2" id="pdMeta"></div>

                  <div class="d-flex align-items-baseline gap-2 mb-2">
                    <span class="pd-price" id="pdPrice"></span>
                    <span class="text-muted text-decoration-line-through small" id="pdOldPrice"></span>
                    <span class="badge text-bg-danger d-none" id="pdDiscount"></span>
                  </div>

                  <div class="d-flex align-items-center gap-3 mb-2">
                    <span class="small text-muted" style="width:110px;">Chọn đơn vị tính</span>
                    <div class="d-flex gap-2 flex-wrap" id="pdUnits"></div>
                  </div>

                  <div class="d-flex align-items-center gap-3 mb-3">
                    <span class="small text-muted" style="width:110px;">Chọn số lượng</span>
                    <div class="input-group input-group-sm" style="width:120px;">
                      <button class="btn btn-outline-secondary" type="button" id="pdQtyMinus">-</button>
                      <input type="text" class="form-control text-center" id="pdQtyInput" value="1" readonly />
                      <button class="btn btn-outline-secondary" type="button" id="pdQtyPlus">+</button>
                    </div>
                  </div>

                  <div class="d-flex gap-2 flex-wrap mb-3">
                    <button type="button" class="btn btn-primary fw-bold px-4 rounded-pill" id="pdBuyBtn">Chọn mua</button>
                    <button type="button" class="btn btn-outline-primary fw-bold px-4 rounded-pill" id="pdFindStoreBtn">Tìm nhà thuốc</button>
                  </div>

                  <div class="pd-promo-box">
                    <div class="fw-bold text-warning-emphasis mb-1">Khuyến mại được áp dụng</div>
                    <div id="pdPromo"></div>
                  </div>

                  <table class="pd-specs w-100" id="pdSpecs"></table>
                </div>
              </div>

              <div class="pd-tabs-layout">
                <div class="pd-tab-nav" id="pdTabNav"></div>
                <div>
                  <div class="d-flex justify-content-between align-items-center flex-wrap gap-2 mb-2">
                    <h3 class="h5 fw-bold m-0" id="pdTabHeading"></h3>
                    <div class="btn-group btn-group-sm">
                      <button type="button" class="btn btn-primary" id="pdFontDefault">Mặc định</button>
                      <button type="button" class="btn btn-outline-primary" id="pdFontLarge">Lớn hơn</button>
                    </div>
                  </div>
                  <div id="pdTabBody"></div>
                </div>
              </div>
            </div>

            <div class="pd-sticky-bar">
              <div>
                <div class="fw-bold small" id="pdStickyName"></div>
                <div class="fw-bold text-primary" id="pdStickyPrice"></div>
              </div>
              <div class="d-flex align-items-center gap-2 flex-wrap">
                <span class="badge text-bg-light border" id="pdStickyUnit"></span>
                <span class="small">SL: <b id="pdStickyQty">1</b></span>
                <button type="button" class="btn btn-primary btn-sm fw-bold rounded-pill px-3" id="pdStickyBuy">Chọn mua</button>
                <button type="button" class="btn btn-outline-primary btn-sm fw-bold rounded-pill px-3" id="pdStickyStore">Tìm nhà thuốc</button>
              </div>
            </div>
          </div>
        </div>
      </div>
    `;

    document.body.insertAdjacentHTML("beforeend", html);
    modalInstance = new bootstrap.Modal(document.getElementById("productDetailModal"));

    document.getElementById("pdQtyMinus").addEventListener("click", () => {
      qty = Math.max(1, qty - 1);
      syncQty();
    });
    document.getElementById("pdQtyPlus").addEventListener("click", () => {
      qty += 1;
      syncQty();
    });

    document.getElementById("pdFontDefault").addEventListener("click", () => {
      largeText = false;
      renderTabContent();
    });
    document.getElementById("pdFontLarge").addEventListener("click", () => {
      largeText = true;
      renderTabContent();
    });

    const handleBuy = () => {
      if (!currentProduct) return;
      document.dispatchEvent(new CustomEvent("qlnt:add-to-cart", {
        detail: { ...currentProduct, unit: selectedUnit, so_luong: qty }
      }));
      modalInstance.hide();
    };
    document.getElementById("pdBuyBtn").addEventListener("click", handleBuy);
    document.getElementById("pdStickyBuy").addEventListener("click", handleBuy);

    const handleStore = () => {
      modalInstance.hide();
      const storeBtn = document.getElementById("btnSwitchStoreTab");
      if (storeBtn) storeBtn.click();
    };
    document.getElementById("pdFindStoreBtn").addEventListener("click", handleStore);
    document.getElementById("pdStickyStore").addEventListener("click", handleStore);
  }

  function syncQty() {
    document.getElementById("pdQtyInput").value = String(qty);
    document.getElementById("pdStickyQty").textContent = String(qty);
    document.getElementById("pdStickyUnit").textContent = selectedUnit;
  }

  function renderTabContent() {
    const body = document.getElementById("pdTabBody");
    const tabs = (currentProduct && currentProduct.tabs) || DEFAULT_DETAIL.tabs;
    document.getElementById("pdTabHeading").textContent = activeTab;
    body.textContent = tabs[activeTab] || "";
    body.classList.toggle("pd-content-large", largeText);

    document.getElementById("pdFontDefault").className = largeText ? "btn btn-outline-primary" : "btn btn-primary";
    document.getElementById("pdFontLarge").className = largeText ? "btn btn-primary" : "btn btn-outline-primary";
  }

  function open(product) {
    ensureModal();
    const d = { ...DEFAULT_DETAIL, ...product };
    currentProduct = d;
    qty = 1;
    selectedUnit = d.dvt || (d.units && d.units[0]) || "Chai";
    activeTab = Object.keys(d.tabs)[0];

    document.getElementById("pdBreadcrumb").textContent = d.breadcrumb;
    document.getElementById("pdMainImage").textContent = d.ten;
    document.getElementById("pdOrigin").textContent = d.origin;
    document.getElementById("pdBrand").textContent = d.brand;
    document.getElementById("pdName").textContent = d.ten;
    document.getElementById("pdMeta").textContent = `${d.ma || d.ma_thuoc || ""} • ${d.rating}`;
    document.getElementById("pdPrice").textContent = `${Number(d.gia || 0).toLocaleString("vi-VN")}đ / ${selectedUnit}`;
    document.getElementById("pdOldPrice").textContent = d.cu ? `${Number(d.cu).toLocaleString("vi-VN")}đ` : "";
    document.getElementById("pdPromo").textContent = d.promo;
    document.getElementById("pdStickyName").textContent = d.ten;
    document.getElementById("pdStickyPrice").textContent = `${Number(d.gia || 0).toLocaleString("vi-VN")}đ`;

    const badge = document.getElementById("pdDiscount");
    badge.classList.toggle("d-none", !d.giam);
    if (d.giam) badge.textContent = `-${d.giam}%`;

    const thumbs = document.getElementById("pdThumbs");
    thumbs.innerHTML = ["Ảnh 1", "Ảnh 2", "Ảnh 3", "Ảnh 4"].map((t, i) => `
      <button type="button" class="pd-thumb ${i === 0 ? "active" : ""}">${t}</button>
    `).join("");

    const unitsEl = document.getElementById("pdUnits");
    unitsEl.innerHTML = (d.units || [selectedUnit]).map((u) => `
      <button type="button" class="btn btn-sm rounded-pill ${u === selectedUnit ? "btn-primary" : "btn-outline-secondary"}" data-unit="${u}">${u}</button>
    `).join("");
    unitsEl.querySelectorAll("[data-unit]").forEach((btn) => {
      btn.addEventListener("click", () => {
        selectedUnit = btn.dataset.unit;
        document.getElementById("pdPrice").textContent = `${Number(d.gia || 0).toLocaleString("vi-VN")}đ / ${selectedUnit}`;
        syncQty();
        unitsEl.querySelectorAll("[data-unit]").forEach((b) => {
          b.className = `btn btn-sm rounded-pill ${b.dataset.unit === selectedUnit ? "btn-primary" : "btn-outline-secondary"}`;
        });
      });
    });

    document.getElementById("pdSpecs").innerHTML = Object.entries(d.specs || {})
      .map(([k, v]) => `<tr><td>${k}</td><td>${v}</td></tr>`)
      .join("");

    const tabNav = document.getElementById("pdTabNav");
    tabNav.innerHTML = Object.keys(d.tabs).map((name) => `
      <button type="button" class="pd-tab-btn ${name === activeTab ? "active" : ""}" data-tab="${name}">${name}</button>
    `).join("");
    tabNav.querySelectorAll("[data-tab]").forEach((btn) => {
      btn.addEventListener("click", () => {
        activeTab = btn.dataset.tab;
        tabNav.querySelectorAll("[data-tab]").forEach((b) => b.classList.toggle("active", b.dataset.tab === activeTab));
        renderTabContent();
      });
    });

    syncQty();
    renderTabContent();
    modalInstance.show();
  }

  window.QLNT_DETAIL = { open };
})();