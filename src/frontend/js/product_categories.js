(function () {
  const pathname = window.location.pathname.replace(/\\/g, "/");
  const rootPrefix = pathname.includes("/pages/") ? "../" : "./";

  const CATEGORIES = [
    {
      key: "mua_thuoc",
      label: "Cần mua thuốc",
      icon: "💊",
      pageUrl: `${rootPrefix}pos.html`,
      pageText: "Mở POS bán nhanh →",
      products: [
        { sku: "TH001", badge: "Thuốc OTC", name: "Paracetamol 500mg giảm đau hạ sốt", price: 25000, unit: "Hộp" },
        { sku: "TH002", badge: "Kháng sinh", name: "Amoxicillin 500mg (kê đơn)", price: 65000, unit: "Hộp" },
        { sku: "TH003", badge: "Hô hấp", name: "Siro ho Prospan 100ml", price: 78000, unit: "Chai" },
        { sku: "TH004", badge: "Tiêu hóa", name: "Men vi sinh Enterogermina 2 tỷ", price: 145000, unit: "Hộp" },
      ],
    },
    {
      key: "tu_van",
      label: "Tư vấn với Dược Sĩ",
      icon: "👩‍⚕️",
      openAi: true,
      pageUrl: "#",
      pageText: "Mở khung chat AI →",
      products: [
        { sku: "TV001", badge: "Gợi ý liều dùng", name: "Tư vấn thuốc cảm cúm theo triệu chứng", price: 0, unit: "Miễn phí" },
        { sku: "TV002", badge: "Kiểm tra tương tác", name: "Tra cứu tương tác thuốc đang dùng", price: 0, unit: "Miễn phí" },
        { sku: "TV003", badge: "Mẹ & Bé", name: "Tư vấn vitamin và chăm sóc da bé", price: 0, unit: "Miễn phí" },
        { sku: "TV004", badge: "Hạn sử dụng", name: "Hướng dẫn bảo quản thuốc tại nhà", price: 0, unit: "Miễn phí" },
      ],
    },
    {
      key: "don_cua_toi",
      label: "Đơn của tôi",
      icon: "🧾",
      pageUrl: `${rootPrefix}pages/ban_hang.html`,
      pageText: "Xem tất cả hóa đơn →",
      products: [
        { sku: "DH001", badge: "Gần đây", name: "Đơn thuốc cảm cúm tổng hợp", price: 120000, unit: "Đơn" },
        { sku: "DH002", badge: "Chờ giao", name: "Combo Vitamin C + Kẽm tăng đề kháng", price: 195000, unit: "Đơn" },
        { sku: "DH003", badge: "Hoàn tất", name: "Thuốc dạ dày & Men tiêu hóa", price: 210000, unit: "Đơn" },
        { sku: "DH004", badge: "Hoàn tất", name: "Bộ chăm sóc da dịu nhẹ Aveeno Baby", price: 335000, unit: "Đơn" },
      ],
    },
    {
      key: "tim_nha_thuoc",
      label: "Tìm nhà thuốc",
      icon: "📍",
      pageUrl: `${rootPrefix}pages/nha_cung_cap.html`,
      pageText: "Xem danh sách NCC / chi nhánh →",
      products: [
        { sku: "CN001", badge: "Đang mở cửa", name: "QLNHATHUOC - Chi nhánh Trung tâm", price: 0, unit: "07:00 - 22:00" },
        { sku: "CN002", badge: "Đang mở cửa", name: "QLNHATHUOC - Chi nhánh Phú Nhuận", price: 0, unit: "07:30 - 21:30" },
        { sku: "CN003", badge: "Kho tổng", name: "Kho phân phối dược phẩm miền Trung", price: 0, unit: "08:00 - 17:30" },
        { sku: "CN004", badge: "Đối tác", name: "Nhà cung cấp Dược phẩm chuẩn GPP", price: 0, unit: "Liên hệ" },
      ],
    },
    {
      key: "tiem_vac_xin",
      label: "Tiêm Vắc xin",
      icon: "💉",
      pageUrl: `${rootPrefix}pages/canh_bao.html?tab=vaccine`,
      pageText: "Theo dõi lịch & lô tồn →",
      products: [
        { sku: "VX001", badge: "Cúm mùa", name: "Vắc xin Cúm tứ giá Vaxigrip Tetra", price: 356000, unit: "Liều" },
        { sku: "VX002", badge: "HPV", name: "Vắc xin Gardasil 9 phòng ung thư", price: 2950000, unit: "Liều" },
        { sku: "VX003", badge: "Phế cầu", name: "Vắc xin Prevenar 13 phòng viêm phổi", price: 1290000, unit: "Liều" },
        { sku: "VX004", badge: "Viêm gan B", name: "Vắc xin Engerix-B người lớn", price: 220000, unit: "Liều" },
      ],
    },
    {
      key: "tra_thuoc",
      label: "Tra thuốc chính hãng",
      icon: "🛡️",
      pageUrl: `${rootPrefix}pages/thuoc.html`,
      pageText: "Mở trang tra cứu chi tiết →",
      products: [
        { sku: "CK001", badge: "Số ĐK: VD-24819", name: "Panadol Extra hộp 15 vỉ", price: 230000, unit: "Hộp" },
        { sku: "CK002", badge: "Số ĐK: VN-19822", name: "Aveeno Baby Soothing Relief Cream", price: 285000, unit: "Tuýp" },
        { sku: "CK003", badge: "Số ĐK: VD-31045", name: "Efferalgan 500mg sủi", price: 52000, unit: "Hộp" },
        { sku: "CK004", badge: "Số ĐK: VN-21409", name: "BioGaia Protectis Drops 5ml", price: 415000, unit: "Lọ" },
      ],
    },
  ];

  const formatPrice = (price, unit) =>
    price > 0 ? `${price.toLocaleString("vi-VN")}đ / ${unit}` : unit;

  function mount() {
    const barHost = document.getElementById("qlnt-categories");
    const panelHost = document.getElementById("qlnt-category-products");
    if (!barHost || !panelHost) return;

    let activeKey = CATEGORIES[0].key;

    function renderBar() {
      barHost.innerHTML = CATEGORIES.map(
        (cat) => `
          <button type="button" class="product-cat-btn ${cat.key === activeKey ? "is-active" : ""}" data-cat="${cat.key}">
            <span class="product-cat-icon">${cat.icon}</span>
            <span>${cat.label}</span>
          </button>
        `
      ).join("");

      barHost.querySelectorAll("[data-cat]").forEach((btn) => {
        btn.addEventListener("click", () => {
          activeKey = btn.dataset.cat;
          const selected = CATEGORIES.find((c) => c.key === activeKey);
          renderBar();
          renderPanel();
          if (selected?.openAi && typeof window.openAiChat === "function") {
            window.openAiChat();
          }
        });
      });
    }

    function renderPanel() {
      const cat = CATEGORIES.find((c) => c.key === activeKey) || CATEGORIES[0];
      panelHost.innerHTML = `
        <section class="product-group-panel">
          <div class="product-group-header">
            <h2 class="product-group-title">${cat.icon} ${cat.label}</h2>
            <a class="product-group-link" href="${cat.pageUrl}" ${cat.openAi ? 'data-open-ai="1"' : ""}>${cat.pageText}</a>
          </div>
          <div class="product-grid">
            ${cat.products
              .map(
                (p) => `
                  <article class="product-item">
                    <div class="product-thumb">${cat.icon}</div>
                    <span class="product-badge">${p.badge}</span>
                    <h3 class="product-name">${p.name}</h3>
                    <div class="product-price">${formatPrice(p.price, p.unit)}</div>
                    <button type="button" class="product-action" data-sku="${p.sku}" data-open-ai="${cat.openAi ? "1" : "0"}">
                      ${cat.openAi ? "Chat tư vấn ngay" : "Chọn sản phẩm"}
                    </button>
                  </article>
                `
              )
              .join("")}
          </div>
        </section>
      `;

      panelHost.querySelectorAll("[data-open-ai='1']").forEach((el) => {
        el.addEventListener("click", (e) => {
          e.preventDefault();
          if (typeof window.openAiChat === "function") window.openAiChat();
        });
      });

      panelHost.querySelectorAll(".product-action[data-open-ai='0']").forEach((btn) => {
        btn.addEventListener("click", () => {
          const sku = btn.dataset.sku;
          localStorage.setItem("qlnt_selected_sku", sku);
          window.location.href = `${rootPrefix}pos.html?sku=${encodeURIComponent(sku)}`;
        });
      });
    }

    renderBar();
    renderPanel();
  }

  document.addEventListener("DOMContentLoaded", mount);
})();