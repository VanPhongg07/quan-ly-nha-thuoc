(function () {
  const esc = (value) => String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");

  function classify(name) {
    const text = String(name || "");
    if (/chống nắng|kem|sữa rửa mặt|dưỡng|serum|mặt nạ|toner|tẩy trang/i.test(text)) return "cham-soc-da-mat";
    if (/máy|nhiệt kế|kim lấy máu|que thử|thiết bị/i.test(text)) return "theo-doi-suc-khoe";
    if (/gel|băng vệ sinh|dung dịch vệ sinh|bao cao su|băng cá nhân/i.test(text)) return "sinh-ly-noi-tiet";
    if (/dạ dày|táo bón|đại tràng|gaviscon|forlax|fortrans|tiêu hóa/i.test(text)) return "tieu-hoa";
    if (/tim|huyết áp|mạch|card|valsartan|telmisartan/i.test(text)) return "tim-mach-huyet-ap";
    if (/tã|trẻ em|glico|mustela|pororo|bimunica/i.test(text)) return "cham-soc-me-va-be";
    if (/thần kinh|hoạt huyết|ginkgo|tuần hoàn|chóng mặt/i.test(text)) return "than-kinh-nao";
    if (/thuốc|viên|paracetamol|ibuprofen|cetirizin|clorpheniramin|no-spa/i.test(text)) return "thuoc-otc";
    if (/vitamin|calcium|canxi|kẽm|sắt|omega|magnesium|khoáng|collagen/i.test(text)) return "vitamin-khoang-chat";
    return "vitamin-khoang-chat";
  }

  async function renderFullCatalog() {
    const grid = document.getElementById("posProductGrid");
    if (!grid) return;

    try {
      const response = await fetch("./public/products-manifest.json", { cache: "no-store" });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const items = await response.json();
      if (!Array.isArray(items) || !items.length) return;

      const products = items.map((item) => ({
        ma: item.ma,
        ten: item.ten,
        dvt: item.dvt || "Hộp",
        gia: Number(item.gia || 0),
        cu: Number(item.cu || 0),
        stock: Number(item.stock ?? item.tonKho ?? 0),
        img: item.img || "",
        cat: classify(item.ten)
      }));

      window.renderPosFullCatalog = (category = "all", query = "") => {
        const q = String(query).trim().toLowerCase();
        const rows = products.filter((product) => {
          const okCategory = category === "all" ||
            (category === "fefo" ? product.stock > 0 : product.cat === category);
          const okQuery = !q ||
            product.ten.toLowerCase().includes(q) ||
            String(product.ma).toLowerCase().includes(q);
          return okCategory && okQuery;
        });

        grid.innerHTML = rows.map((product) => `
          <article class="lc-card">
            <div>
              <span class="badge ${product.stock > 0 ? "text-bg-info" : "text-bg-secondary"} mb-2">${product.stock > 0 ? "FEFO" : "Hết hàng"}</span>
              ${product.img ? `<div class="pos-product-thumb mb-2"><img src="${esc(product.img)}" alt="${esc(product.ten)}" loading="lazy" /></div>` : ""}
              <div class="fw-bold">${esc(product.ten)}</div>
              <div class="small text-muted">${esc(product.ma)} • ${esc(product.dvt)} • Còn ${product.stock}</div>
            </div>
            <div>
              <div class="lc-price mb-1">${product.gia.toLocaleString("vi-VN")}đ / ${esc(product.dvt)}</div>
              ${product.cu ? `<div class="lc-price-old mb-2">${product.cu.toLocaleString("vi-VN")}đ</div>` : ""}
              <button type="button" class="btn btn-primary btn-sm w-100" ${product.stock <= 0 ? "disabled" : ""}>${product.stock <= 0 ? "Hết hàng" : "Thêm vào giỏ"}</button>
            </div>
          </article>
        `).join("");

        const featuredCounts = {
          "than-kinh-nao": products.filter((p) => p.cat === "than-kinh-nao").length,
          "vitamin-khoang-chat": products.filter((p) => p.cat === "vitamin-khoang-chat").length,
          "sinh-ly-noi-tiet": products.filter((p) => p.cat === "sinh-ly-noi-tiet").length,
          "tim-mach-huyet-ap": products.filter((p) => p.cat === "tim-mach-huyet-ap").length,
          "tieu-hoa": products.filter((p) => p.cat === "tieu-hoa").length,
          "cham-soc-da-mat": products.filter((p) => p.cat === "cham-soc-da-mat").length
        };

        document.querySelectorAll("#posFeaturedCategoriesGrid [data-cat]").forEach((button) => {
          const countEl = button.querySelector(".lc-featured-count");
          if (countEl) countEl.textContent = `${featuredCounts[button.dataset.cat] || 0} sản phẩm`;
        });

        document.querySelectorAll("#posCategoryChips [data-cat]").forEach((button) => {
          button.onclick = () => window.renderPosFullCatalog(button.dataset.cat, "");
        });
      };

      window.renderPosFullCatalog("all", "");
    } catch (_) {}
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", renderFullCatalog);
  } else {
    renderFullCatalog();
  }
})();
