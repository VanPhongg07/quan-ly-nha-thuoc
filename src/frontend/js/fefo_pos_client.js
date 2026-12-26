(function () {
  const CART_STORAGE_KEY = "qlnt_pos_cart_v1";

  function _getToken() {
    return (
      (window.QLNT_AUTH && typeof window.QLNT_AUTH.getToken === "function"
        ? window.QLNT_AUTH.getToken()
        : "") ||
      localStorage.getItem("token") ||
      localStorage.getItem("access_token") ||
      ""
    );
  }

  function _getApiBase() {
    return (window.CONFIG && window.CONFIG.API_BASE_URL) || "http://127.0.0.1:8000/api";
  }

  async function _request(path, options = {}) {
    const token = _getToken();
    const res = await fetch(`${_getApiBase()}${path}`, {
      ...options,
      headers: {
        "Content-Type": "application/json",
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
        ...(options.headers || {}),
      },
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      throw new Error(data.detail || data.message || `Lỗi API (HTTP ${res.status})`);
    }
    return data;
  }

  function loadCart(storageKey = CART_STORAGE_KEY) {
    try {
      const raw = localStorage.getItem(storageKey);
      const parsed = raw ? JSON.parse(raw) : [];
      return Array.isArray(parsed) ? parsed : [];
    } catch {
      return [];
    }
  }

  function saveCart(cart, storageKey = CART_STORAGE_KEY) {
    try {
      localStorage.setItem(storageKey, JSON.stringify(Array.isArray(cart) ? cart : []));
    } catch {
      // Bỏ qua nếu trình duyệt chặn localStorage
    }
  }

  function clearCart(storageKey = CART_STORAGE_KEY) {
    try {
      localStorage.removeItem(storageKey);
    } catch {
      // Bỏ qua nếu trình duyệt chặn localStorage
    }
  }

  async function previewFefo(items, options = {}) {
    return _request("/ban-hang/xem-truoc-fefo", {
      method: "POST",
      body: JSON.stringify({
        MaKH: options.maKhachHang || null,
        ThongTinDonBacSi: options.thongTinDonBacSi || null,
        GhiChu: options.ghiChu || null,
        items: (items || []).map((it) => ({
          MaThuoc: Number(it.MaThuoc ?? it.ma_thuoc),
          SoLuongBan: Number(it.SoLuongBan ?? it.SoLuong ?? it.so_luong),
          DonGiaBan: it.DonGiaBan ?? it.don_gia_ban ?? null,
        })),
      }),
    });
  }

  async function checkout(items, options = {}) {
    if (!Array.isArray(items) || items.length === 0) {
      throw new Error("Giỏ hàng đang trống. Vui lòng thêm ít nhất một thuốc trước khi thanh toán.");
    }

    const normalizedItems = items.map((it) => ({
      MaThuoc: Number(it.MaThuoc ?? it.ma_thuoc),
      SoLuongBan: Number(it.SoLuongBan ?? it.SoLuong ?? it.so_luong),
      DonGiaBan: it.DonGiaBan ?? it.don_gia_ban ?? null,
    }));

    if (normalizedItems.some((it) => !Number.isFinite(it.MaThuoc) || it.MaThuoc <= 0 || !Number.isFinite(it.SoLuongBan) || it.SoLuongBan <= 0)) {
      throw new Error("Mã thuốc phải là số nguyên dương và số lượng bán phải lớn hơn 0.");
    }

    const data = await _request("/ban-hang/hoa-don", {
      method: "POST",
      body: JSON.stringify({
        MaKH: options.maKhachHang || null,
        ThongTinDonBacSi: options.thongTinDonBacSi || null,
        GhiChu: options.ghiChu || "Bán lẻ FEFO",
        items: normalizedItems,
      }),
    });

    return {
      ...data,
      ma_hoa_don: data.MaHD ?? data.ma_hoa_don,
    };
  }

  async function getInvoices(filters = {}) {
    const params = new URLSearchParams();
    if (filters.limit) params.set("limit", String(filters.limit));
    if (filters.tu_ngay) params.set("tu_ngay", filters.tu_ngay);
    if (filters.den_ngay) params.set("den_ngay", filters.den_ngay);
    if (filters.tu_khoa) params.set("tu_khoa", filters.tu_khoa);
    const qs = params.toString();
    return _request(`/ban-hang/hoa-don${qs ? `?${qs}` : ""}`);
  }

  async function getInvoiceDetail(maHd) {
    return _request(`/ban-hang/hoa-don/${encodeURIComponent(maHd)}`);
  }

  async function lookupCustomer(soDienThoai) {
    return _request(`/ban-hang/khach-hang/tra-cuu?so_dien_thoai=${encodeURIComponent(soDienThoai || "")}`);
  }

  window.QLNT_FEFO = {
    CART_STORAGE_KEY,
    loadCart,
    saveCart,
    clearCart,
    previewFefo,
    checkout,
    getInvoices,
    getInvoiceDetail,
    lookupCustomer,
  };
})();