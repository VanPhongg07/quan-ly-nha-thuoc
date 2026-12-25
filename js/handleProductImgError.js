window.handleProductImgError = (imgEl, ma) => {
  if (!imgEl || imgEl.dataset.fallbackDone) return;
  const code = String(ma || "").trim();
  const enc = encodeURIComponent(code);
  const fallbacks = [
    `assets/products/${enc}.png`,
    `assets/products/${enc}.jpg`,
    `assets/products/${enc}.jpeg`
  ];
  const step = Number(imgEl.dataset.fbStep || "0");
  const curSrc = imgEl.getAttribute("src") || "";

  if (step < fallbacks.length && !curSrc.startsWith("data:")) {
    imgEl.dataset.fbStep = String(step + 1);
    imgEl.src = fallbacks[step];
    return;
  }

  imgEl.dataset.fallbackDone = "1";
  const parent = imgEl.parentElement;
  if (parent) {
    parent.innerHTML = `<span class="small fw-bold text-primary">${escapeHtml(code || "SP")}</span>`;
  }
};