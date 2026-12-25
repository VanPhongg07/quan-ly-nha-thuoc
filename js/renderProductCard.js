const renderProductCard = (p, compact = false) => {
  const src = getProductImageSrc(p);
  const stock = typeof getStockForMa === "function" ? getStockForMa(p.ma) : 0;
  const stockCls = stock <= 0 ? "out" : stock <= 10 ? "low" : "";
  const stockTxt = stock <= 0 ? "Hết lô" : `Tồn FEFO: ${stock}`;
  const fmt = typeof fmtVnd === "function"
    ? fmtVnd
    : (n) => `${Number(n || 0).toLocaleString("vi-VN")}đ`;
  const safeMaJs = String(p.ma ?? "").replace(/\\/g, "\\\\").replace(/'/g, "\\'");

  return `
    <article class="lc-card" data-ma="${escapeHtml(p.ma)}">
      ${p.giam ? `<span class="lc-badge-discount">-${escapeHtml(p.giam)}%</span>` : ""}
      <div>
        <div class="lc-card-thumb">
          <img src="${escapeHtml(src)}" alt="${escapeHtml(p.ten)}" loading="lazy" onerror="handleProductImgError(this, '${safeMaJs}')" />
        </div>
        <div class="small fw-bold lc-card-title">${escapeHtml(p.ten)}</div>
        ${compact ? "" : `<div class="d-flex justify-content-between align-items-center mt-1"><span class="small text-muted">${escapeHtml(p.dvt || "")}</span><span class="lc-stock-pill ${stockCls}">${stockTxt}</span></div>`}
      </div>
      <div>
        <div class="d-flex align-items-baseline gap-2 flex-wrap">
          <span class="lc-price">${fmt(p.gia)}</span>
          ${p.cu ? `<span class="lc-price-old">${fmt(p.cu)}</span>` : ""}
        </div>
        ${p.promo ? `<span class="lc-promo-tag">${escapeHtml(p.promo)}</span>` : ""}
        <button type="button" class="btn btn-primary btn-sm w-100 rounded-pill mt-2 btn-add-cart" data-ma="${escapeHtml(p.ma)}">Chọn mua</button>
      </div>
    </article>`;
};