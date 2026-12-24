(function () {
  const pathname = window.location.pathname.replace(/\\/g, "/");
  const isInPagesDir = pathname.includes("/pages/");
  const rootPrefix = isInPagesDir ? "../" : "./";

  const ROUTES = {
    pos: `${rootPrefix}pos.html`,
    ban_hang: `${rootPrefix}pages/ban_hang.html`,
    thuoc: `${rootPrefix}pages/thuoc.html`,
    nhap_kho: `${rootPrefix}pages/nhap_kho.html`,
    nha_cung_cap: `${rootPrefix}pages/nha_cung_cap.html`,
    canh_bao: `${rootPrefix}pages/canh_bao.html`,
    login: `${rootPrefix}pages/login.html`,
  };

  const NAV_ITEMS = [
    { key: "pos", label: "POS / Bán nhanh", path: ROUTES.pos, roles: ["QuanLy", "DuocSi"] },
    { key: "ban_hang", label: "Bán hàng & Hóa đơn", path: ROUTES.ban_hang, roles: ["QuanLy", "DuocSi"] },
    { key: "thuoc", label: "Thuốc & Lô thuốc", path: ROUTES.thuoc, roles: ["QuanLy", "DuocSi", "ThuKho"] },
    { key: "nhap_kho", label: "Nhập kho", path: ROUTES.nhap_kho, roles: ["QuanLy", "ThuKho"] },
    { key: "nha_cung_cap", label: "Nhà cung cấp", path: ROUTES.nha_cung_cap, roles: ["QuanLy", "ThuKho"] },
    { key: "canh_bao", label: "Cảnh báo tồn / HSD", path: ROUTES.canh_bao, roles: ["QuanLy", "DuocSi", "ThuKho"] },
  ];

  function getCurrentUser() {
    const raw =
      localStorage.getItem("user") ||
      localStorage.getItem("currentUser") ||
      sessionStorage.getItem("user");
    if (!raw) return null;
    try {
      return JSON.parse(raw);
    } catch {
      return null;
    }
  }

  function goTo(routeKey) {
    const target = ROUTES[routeKey] || routeKey;
    if (target) {
      window.location.href = target;
    }
  }

  function logout() {
    localStorage.removeItem("token");
    localStorage.removeItem("access_token");
    localStorage.removeItem("user");
    localStorage.removeItem("currentUser");
    sessionStorage.clear();
    goTo("login");
  }

  function syncStaticLinks() {
    document.querySelectorAll("[data-route]").forEach((el) => {
      const key = el.getAttribute("data-route");
      if (key && ROUTES[key]) {
        if (el.tagName === "A") {
          el.setAttribute("href", ROUTES[key]);
        } else {
          el.addEventListener("click", (e) => {
            e.preventDefault();
            goTo(key);
          });
        }
      }
    });

    document.querySelectorAll("a[href]").forEach((a) => {
      const href = a.getAttribute("href");
      if (!href || href.startsWith("http") || href.startsWith("#") || href.startsWith("mailto:")) {
        return;
      }
      const fixedHref = href
        .replace(/ban-hang\.html/gi, "ban_hang.html")
        .replace(/canh-bao\.html/gi, "canh_bao.html")
        .replace(/nha-cung-cap\.html/gi, "nha_cung_cap.html")
        .replace(/nhap-kho\.html/gi, "nhap_kho.html")
        .replace(/pages\/pos\.html/gi, "pos.html");

      if (fixedHref !== href) {
        a.setAttribute("href", fixedHref);
      }
    });
  }

  function renderNav(containerSelector = "#sidebar-nav, #main-nav, nav") {
    const container = document.querySelector(containerSelector);
    if (!container) return;

    const user = getCurrentUser();
    const role = user?.VaiTro || user?.vai_tro || null;
    const currentFile = pathname.split("/").pop() || "pos.html";

    const filteredItems = NAV_ITEMS.filter((item) => {
      if (!role || !item.roles) return true;
      return item.roles.includes(role);
    });

    container.innerHTML = filteredItems
      .map((item) => {
        const targetFile = item.path.split("/").pop();
        const activeClass = currentFile === targetFile ? " active is-active" : "";
        return `<a href="${item.path}" class="nav-link${activeClass}" data-nav="${item.key}">${item.label}</a>`;
      })
      .join("");
  }

  window.QLNHATHUOC_NAV = {
    ROUTES,
    NAV_ITEMS,
    rootPrefix,
    goTo,
    renderNav,
    syncStaticLinks,
    logout,
    getCurrentUser,
  };

  document.addEventListener("DOMContentLoaded", () => {
    renderNav();
    syncStaticLinks();
    document.querySelectorAll("[data-logout], .btn-logout, #btn-logout").forEach((el) => {
      el.addEventListener("click", (e) => {
        e.preventDefault();
        logout();
      });
    });
  });
})();