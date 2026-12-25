(function () {
  const TOKEN_KEYS = ["access_token", "token", "qlnt_token"];
  const USER_KEY = "qlnt_user";

  const PHARMACY_CATEGORIES = [
    { id: "all", name: "Tất cả danh mục", icon: "ALL", count: 865, desc: "Toàn bộ hàng hóa đang mở bán tại quầy" },
    { id: "than-kinh-nao", name: "Thần kinh não", icon: "🧠", count: 55, desc: "Hoạt huyết, tuần hoàn não, giảm căng thẳng" },
    { id: "vitamin-khoang-chat", name: "Vitamin & Khoáng chất", icon: "VIT", count: 148, desc: "Vitamin C, D3, K2, Canxi, Sắt, Kẽm, Omega 3" },
    { id: "sinh-ly-noi-tiet", name: "Sinh lý - Nội tiết tố", icon: "⚗️", count: 42, desc: "Cân bằng nội tiết và hỗ trợ sinh lý" },
    { id: "tim-mach-huyet-ap", name: "Tim mạch - Huyết áp", icon: "❤️", count: 23, desc: "Theo dõi và hỗ trợ tim mạch, huyết áp" },
    { id: "mien-dich-de-khang", name: "Miễn dịch - Đề kháng", icon: "🛡️", count: 28, desc: "Tăng đề kháng cho trẻ và người lớn" },
    { id: "tieu-hoa", name: "Tiêu hóa", icon: "🩺", count: 73, desc: "Men vi sinh, hỗ trợ dạ dày, nhuận tràng" },
    { id: "cham-soc-da-mat", name: "Chăm sóc da mặt", icon: "✨", count: 177, desc: "Làm sạch, chống nắng, phục hồi hàng rào da" },
    { id: "cham-soc-me-va-be", name: "Chăm sóc mẹ và bé", icon: "👶", count: 52, desc: "Sữa công thức, men vi sinh, bù điện giải, chăm sóc" },
    { id: "ho-tro-lam-dep", name: "Hỗ trợ làm đẹp", icon: "💎", count: 25, desc: "Collagen, dưỡng tóc, chống oxy hóa" },
    { id: "ho-tro-tinh-duc", name: "Hỗ trợ tình dục", icon: "💊", count: 53, desc: "Sản phẩm hỗ trợ chuyên biệt" },
    { id: "sua", name: "Sữa", icon: "🥛", count: 54, desc: "Sữa dinh dưỡng, sữa y học, lô FEFO" },
    { id: "theo-doi-suc-khoe", name: "Theo dõi sức khoẻ", icon: "⌚", count: 71, desc: "Máy đo huyết áp, nhiệt kế, máy xông, test nhanh" },
    { id: "thuoc-otc", name: "Thuốc không kê đơn", icon: "💊", count: 120, desc: "Hạ sốt, giảm đau, ho, cảm cúm, tiêu hóa" },
    { id: "thuoc-etc", name: "Thuốc kê đơn (ETC)", icon: "📋", count: 64, desc: "Kiểm soát toa thuốc & truy xuất lô chuẩn GPP" },
    { id: "fefo", name: "Lô cận date FEFO", icon: "⏳", count: 19, desc: "Ưu tiên xuất trước lô có hạn dùng gần nhất" },
    { id: "thiet-bi-y-te", name: "Thiết bị y tế", icon: "🩺", count: 38, desc: "Máy đo huyết áp, nhiệt kế, máy xông, test nhanh" }
  ];

  const FEATURED_BRANDS = [
    { id: "jpanwell", name: "JpanWell", sample: "Hỗ trợ huyết áp", query: "JpanWell" },
    { id: "vitatree", name: "VITATREE", sample: "Chiết xuất thiên nhiên", query: "Vitatree" },
    { id: "vitamins-for-life", name: "Vitamins For Life", sample: "Công thức chuyên biệt", query: "Vitamins For Life" },
    { id: "brauer", name: "BRAUER", sample: "Hỗ trợ miễn dịch bé", query: "Brauer" },
    { id: "vitabiotics", name: "VITABIOTICS", sample: "Bổ sung sắt & B12", query: "Feroglobin" }
  ];

  function getApiBase() {
    return (window.CONFIG && window.CONFIG.API_BASE_URL) || "http://127.0.0.1:8000/api";
  }

  function getToken() {
    for (const k of TOKEN_KEYS) {
      const val = localStorage.getItem(k) || sessionStorage.getItem(k);
      if (val && val.trim()) return val.trim();
    }
    return "";
  }

  function saveAuth(data, fallbackUsername) {
    const token = data.access_token || data.token || "";
    if (token) {
      localStorage.setItem("access_token", token);
      localStorage.setItem("token", token);
      localStorage.setItem("qlnt_token", token);
    }
    const rawUser = data.user || data;
    const user = {
      username: rawUser.username || rawUser.TenDangNhap || fallbackUsername || "nhanvien",
      role: rawUser.role || rawUser.VaiTro || data.role || data.VaiTro || "staff",
      full_name: rawUser.full_name || rawUser.HoTen || data.full_name || data.HoTen || fallbackUsername || "Nhân viên nhà thuốc"
    };
    localStorage.setItem(USER_KEY, JSON.stringify(user));
    return user;
  }

  function getUser() {
    try {
      return JSON.parse(localStorage.getItem(USER_KEY) || "null");
    } catch {
      return null;
    }
  }

  function clearAuth() {
    TOKEN_KEYS.forEach((k) => {
      localStorage.removeItem(k);
      sessionStorage.removeItem(k);
    });
    localStorage.removeItem(USER_KEY);
  }

  function formatErrorDetail(detail, status) {
    if (Array.isArray(detail)) {
      const parts = detail.map((d) => {
        const loc = Array.isArray(d.loc) ? d.loc.filter((x) => x !== "body").join(".") : "";
        return loc ? `${loc}: ${d.msg}` : d.msg;
      });
      return parts.filter(Boolean).join(" | ") || `Đăng nhập thất bại (HTTP ${status})`;
    }
    if (typeof detail === "string" && detail.trim()) return detail;
    if (detail && typeof detail === "object") return JSON.stringify(detail);
    return `Đăng nhập thất bại (HTTP ${status})`;
  }

  async function postJsonLogin(url, payload) {
    const res = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });
    let body = null;
    try {
      body = await res.json();
    } catch {
      body = null;
    }
    return { res, body };
  }

  async function login(username, password) {
    const base = getApiBase();
    const url = `${base}/auth/login`;

    const candidates = [
      { identifier: username, password },
      { TenDangNhap: username, MatKhau: password },
      { username, password }
    ];

    let lastRes = null;
    let lastBody = null;

    for (const payload of candidates) {
      const { res, body } = await postJsonLogin(url, payload);
      lastRes = res;
      lastBody = body;

      if (res.ok && body) {
        const user = saveAuth(body, username);
        return { data: body, user };
      }

      if (res.status !== 422) {
        break;
      }
    }

    throw new Error(formatErrorDetail(lastBody && lastBody.detail, lastRes ? lastRes.status : 0));
  }

  function isLoggedIn() {
    return Boolean(getToken());
  }

  function requireLoginRedirect(loginPath) {
    if (!isLoggedIn()) {
      const target = encodeURIComponent(window.location.pathname + window.location.search);
      window.location.replace(`${loginPath}?next=${target}`);
      return false;
    }
    return true;
  }

  function applyRoleVisibility(user) {
    const role = String((user && (user.role || user.VaiTro)) || "").toLowerCase();
    const isAdmin = role === "admin" || role === "quantri";
    document.querySelectorAll("[data-admin-only='1']").forEach((el) => {
      el.style.display = isAdmin ? "" : "none";
    });
  }

  function getAuthHeaders(extraHeaders) {
    const token = getToken();
    const headers = { ...(extraHeaders || {}) };
    if (token) {
      headers.Authorization = `Bearer ${token}`;
    }
    return headers;
  }

  window.QLNT_GATE = {
    PHARMACY_CATEGORIES,
    FEATURED_BRANDS,
    getApiBase,
    getToken,
    getUser,
    isLoggedIn,
    login,
    clearAuth,
    requireLoginRedirect,
    applyRoleVisibility,
    getAuthHeaders
  };
})();