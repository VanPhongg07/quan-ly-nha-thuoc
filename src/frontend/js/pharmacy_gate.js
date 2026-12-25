(function () {
  const TOKEN_KEYS = ["access_token", "token", "qlnt_token"];
  const USER_KEY = "qlnt_user";

  const PHARMACY_CATEGORIES = [
    { id: "all", name: "Táº¥t cáº£ danh má»¥c", icon: "ALL", count: 865, desc: "ToĂ n bá»™ hĂ ng hĂ³a Ä‘ang má»Ÿ bĂ¡n táº¡i quáº§y" },
    { id: "than-kinh-nao", name: "Tháº§n kinh nĂ£o", icon: "đŸ§ ", count: 55, desc: "Hoáº¡t huyáº¿t, tuáº§n hoĂ n nĂ£o, giáº£m cÄƒng tháº³ng" },
    { id: "vitamin-khoang-chat", name: "Vitamin & KhoĂ¡ng cháº¥t", icon: "VIT", count: 148, desc: "Vitamin C, D3, K2, Canxi, Sáº¯t, Káº½m, Omega 3" },
    { id: "sinh-ly-noi-tiet", name: "Sinh lĂ½ - Ná»™i tiáº¿t tá»‘", icon: "â—ï¸", count: 42, desc: "CĂ¢n báº±ng ná»™i tiáº¿t vĂ  há»— trá»£ sinh lĂ½" },
    { id: "tim-mach-huyet-ap", name: "Tim máº¡ch - Huyáº¿t Ă¡p", icon: "â¤ï¸", count: 23, desc: "Theo dĂµi vĂ  há»— trá»£ tim máº¡ch, huyáº¿t Ă¡p" },
    { id: "mien-dich-de-khang", name: "Miá»…n dá»‹ch - Äá» khĂ¡ng", icon: "đŸ›¡ï¸", count: 28, desc: "TÄƒng Ä‘á» khĂ¡ng cho tráº» vĂ  ngÆ°á»i lá»›n" },
    { id: "tieu-hoa", name: "TiĂªu hĂ³a", icon: "đŸ©º", count: 73, desc: "Men vi sinh, há»— trá»£ dáº¡ dĂ y, nhuáº­n trĂ ng" },
    { id: "cham-soc-da-mat", name: "ChÄƒm sĂ³c da máº·t", icon: "âœ¨", count: 177, desc: "LĂ m sáº¡ch, chá»‘ng náº¯ng, phá»¥c há»“i hĂ ng rĂ o da" },
    { id: "cham-soc-me-va-be", name: "ChÄƒm sĂ³c máº¹ vĂ  bĂ©", icon: "đŸ‘¶", count: 52, desc: "Sá»¯a cĂ´ng thá»©c, men vi sinh, bĂ¹ Ä‘iá»‡n giáº£i, chÄƒm sĂ³c" },
    { id: "ho-tro-lam-dep", name: "Há»— trá»£ lĂ m Ä‘áº¹p", icon: "đŸ’", count: 25, desc: "Collagen, dÆ°á»¡ng tĂ³c, chá»‘ng oxy hĂ³a" },
    { id: "ho-tro-tinh-duc", name: "Há»— trá»£ tĂ¬nh dá»¥c", icon: "đŸ’", count: 53, desc: "Sáº£n pháº©m há»— trá»£ chuyĂªn biá»‡t" },
    { id: "sua", name: "Sá»¯a", icon: "đŸ¥›", count: 54, desc: "Sá»¯a dinh dÆ°á»¡ng, sá»¯a y há»c, lĂ´ FEFO" },
    { id: "theo-doi-suc-khoe", name: "Theo dĂµi sá»©c khoáº»", icon: "âŒ", count: 71, desc: "MĂ¡y Ä‘o huyáº¿t Ă¡p, nhiá»‡t káº¿, mĂ¡y xĂ´ng, test nhanh" },
    { id: "thuoc-otc", name: "Thuá»‘c khĂ´ng kĂª Ä‘Æ¡n", icon: "đŸ’", count: 120, desc: "Háº¡ sá»‘t, giáº£m Ä‘au, ho, cáº£m cĂºm, tiĂªu hĂ³a" },
    { id: "thuoc-etc", name: "Thuá»‘c kĂª Ä‘Æ¡n (ETC)", icon: "đŸ“‹", count: 64, desc: "Kiá»ƒm soĂ¡t toa thuá»‘c & truy xuáº¥t lĂ´ chuáº©n GPP" },
    { id: "fefo", name: "LĂ´ cáº­n date FEFO", icon: "â³", count: 19, desc: "Æ¯u tiĂªn xuáº¥t trÆ°á»›c lĂ´ cĂ³ háº¡n dĂ¹ng gáº§n nháº¥t" },
    { id: "thiet-bi-y-te", name: "Thiáº¿t bá»‹ y táº¿", icon: "đŸ©º", count: 38, desc: "MĂ¡y Ä‘o huyáº¿t Ă¡p, nhiá»‡t káº¿, mĂ¡y xĂ´ng, test nhanh" }
  ];

  const FEATURED_BRANDS = [
    { id: "jpanwell", name: "JpanWell", sample: "Há»— trá»£ huyáº¿t Ă¡p", query: "JpanWell" },
    { id: "vitatree", name: "VITATREE", sample: "Chiáº¿t xuáº¥t thiĂªn nhiĂªn", query: "Vitatree" },
    { id: "vitamins-for-life", name: "Vitamins For Life", sample: "CĂ´ng thá»©c chuyĂªn biá»‡t", query: "Vitamins For Life" },
    { id: "brauer", name: "BRAUER", sample: "Há»— trá»£ miá»…n dá»‹ch bĂ©", query: "Brauer" },
    { id: "vitabiotics", name: "VITABIOTICS", sample: "Bá»• sung sáº¯t & B12", query: "Feroglobin" }
  ];

  function getApiBase() {
    return (window.CONFIG && window.CONFIG.API_BASE_URL) || ((window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1") ? "http://127.0.0.1:8000/api" : "");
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
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 4000);
    try {
      const res = await fetch(url, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
        signal: controller.signal
      });
      let body = null;
      try {
        body = await res.json();
      } catch (error) {
        if (error?.name === "AbortError") throw error;
      }
      return { res, body };
    } finally {
      clearTimeout(timeout);
    }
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