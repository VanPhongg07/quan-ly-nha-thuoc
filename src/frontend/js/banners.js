(() => {
  function escapeHtml(value) {
    return String(value ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function resolveBannerUrl(src) {
    if (!src) return "";
    if (/^https?:\/\//i.test(src)) return src;

    const clean = src.replace(/^\/+/, "");
    const pathname = window.location.pathname;

    // Nếu server đặt root ở quan-ly-nha-thuoc (có /src/frontend/ trong URL)
    if (pathname.includes("/src/frontend/")) {
      return clean.startsWith("src/frontend/") ? `/${clean}` : `/src/frontend/${clean}`;
    }

    // Nếu server đặt root ở src/frontend (ví dụ /pages/thuoc.html)
    const stripped = clean.replace(/^src\/frontend\//, "");
    return `/${stripped}`;
  }

  async function loadManifest(candidates) {
    for (const url of candidates) {
      try {
        const res = await fetch(url, { cache: "no-store" });
        if (!res.ok) continue;
        const data = await res.json();
        if (Array.isArray(data) && data.length > 0) return data;
      } catch (_) {}
    }
    return [];
  }

  async function mountBannerCarousel(options = {}) {
    const containerId = options.containerId || "bannerBox";
    const box = document.getElementById(containerId);
    if (!box) return;

    const track = box.querySelector("[data-banner-track]") || box.querySelector(".banner-track");
    const dotsEl = box.querySelector("[data-banner-dots]") || box.querySelector(".banner-dots");
    const prevBtn = box.querySelector("[data-banner-prev]") || box.querySelector(".banner-btn.prev");
    const nextBtn = box.querySelector("[data-banner-next]") || box.querySelector(".banner-btn.next");
    if (!track) return;

    const manifestCandidates = [
      resolveBannerUrl("src/frontend/public/banners/banners.json"),
      "../public/banners/banners.json",
      "./public/banners/banners.json",
      "/src/frontend/public/banners/banners.json",
      "/public/banners/banners.json",
    ];

    const banners = await loadManifest(manifestCandidates);
    if (!banners.length) return;

    track.innerHTML = banners
      .map((item) => {
        const href = escapeHtml(item.href || "#");
        const src = escapeHtml(resolveBannerUrl(item.src));
        const alt = escapeHtml(item.alt || "Banner");
        return `<a class="banner-slide" href="${href}"><img src="${src}" alt="${alt}" loading="lazy"></a>`;
      })
      .join("");

    if (dotsEl) {
      dotsEl.innerHTML = banners
        .map((_, i) => `<button type="button" aria-label="Slide ${i + 1}" class="${i === 0 ? "active" : ""}"></button>`)
        .join("");
    }

    box.classList.remove("d-none");

    let index = 0;
    let timer = null;
    const dots = dotsEl ? [...dotsEl.querySelectorAll("button")] : [];

    function goTo(i) {
      index = (i + banners.length) % banners.length;
      track.style.transform = `translateX(-${index * 100}%)`;
      dots.forEach((d, k) => d.classList.toggle("active", k === index));
    }

    function start() {
      stop();
      if (banners.length > 1) {
        timer = setInterval(() => goTo(index + 1), options.intervalMs || 4500);
      }
    }

    function stop() {
      if (timer) {
        clearInterval(timer);
        timer = null;
      }
    }

    dots.forEach((d, i) =>
      d.addEventListener("click", () => {
        goTo(i);
        start();
      })
    );
    prevBtn?.addEventListener("click", () => {
      goTo(index - 1);
      start();
    });
    nextBtn?.addEventListener("click", () => {
      goTo(index + 1);
      start();
    });

    box.addEventListener("mouseenter", stop);
    box.addEventListener("mouseleave", start);

    goTo(0);
    start();
  }

  window.mountBannerCarousel = mountBannerCarousel;
})();
