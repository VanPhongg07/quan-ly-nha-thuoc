(function () {
  const CART_STORAGE_KEY = "qlnt_pos_cart_v1";
  const CART_META_KEY = "qlnt_pos_cart_meta_v1";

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

  function normalizeCartItem(raw) {
    if (!raw || typeof raw !== "object") return null;
    const maThuoc = parseInt(raw.MaThuoc ?? raw.ma_thuoc, 10);
    const soLuong = parseInt(raw.SoLuong ?? raw.SoLuongBan ?? raw.so_luong, 10);
    const donGia = Number(raw.DonGia ?? raw.DonGiaBan ?? raw.GiaBanLe ?? raw.gia ?? 0);
    if (!Number.isFinite(maThuoc) || maThuoc <= 0) return null;
    if (!Number.isFinite(soLuong) || soLuong <= 0) return null;
    return {
      MaThuoc: maThuoc,
      TenThuoc: String(raw.TenThuoc ?? raw.ten ?? `Thuốc #${maThuoc}`),
      DonViTinh: String(raw.DonViTinh ?? raw.DonViBanLe ?? raw.dvt ?? ""),
      DonGia: Number.isFinite(donGia) && donGia >= 0 ? donGia : 0,
      SoLuong: soLuong,
      LaThuocKeDon: Boolean(raw.LaThuocKeDon ?? raw.la_thuoc_ke_don),
    };
  }

  function loadCart(storageKey = CART_STORAGE_KEY) {
    try {
      const raw = localStorage.getItem(storageKey);
      const parsed = raw ? JSON.parse(raw) : [];
      if (!Array.isArray(parsed)) return [];
      const merged = [];
      for (const entry of parsed) {
        const clean = normalizeCartItem(entry);
        if (!clean) continue;
        const found = merged.find((x) => x.MaThuoc === clean.MaThuoc);
        if (found) found.SoLuong += clean.SoLuong;
        else merged.push(clean);
      }
      return merged;
    } catch {
      return [];
    }
  }

  function saveCart(cart, storageKey = CART_STORAGE_KEY) {
    try {
      const sanitized = Array.isArray(cart)
        ? cart.map(normalizeCartItem).filter(Boolean)
        : [];
      localStorage.setItem(storageKey, JSON.stringify(sanitized));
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

  function loadCartMeta(metaKey = CART_META_KEY) {
    try {
      const raw = localStorage.getItem(metaKey);
      const parsed = raw ? JSON.parse(raw) : null;
      if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
        return { khachHang: null, thongTinDonBacSi: "", ghiChu: "" };
      }
      return {
        khachHang: parsed.khachHang && typeof parsed.khachHang === "object" ? parsed.khachHang : null,
        thongTinDonBacSi: typeof parsed.thongTinDonBacSi === "string" ? parsed.thongTinDonBacSi : "",
        ghiChu: typeof parsed.ghiChu === "string" ? parsed.ghiChu : "",
      };
    } catch {
      return { khachHang: null, thongTinDonBacSi: "", ghiChu: "" };
    }
  }

  function saveCartMeta(meta, metaKey = CART_META_KEY) {
    try {
      localStorage.setItem(
        metaKey,
        JSON.stringify({
          khachHang: meta && meta.khachHang ? meta.khachHang : null,
          thongTinDonBacSi: String((meta && meta.thongTinDonBacSi) || ""),
          ghiChu: String((meta && meta.ghiChu) || ""),
        })
      );
    } catch {
      // Bỏ qua nếu trình duyệt chặn localStorage
    }
  }

  function clearCartMeta(metaKey = CART_META_KEY) {
    try {
      localStorage.removeItem(metaKey);
    } catch {
      // Bỏ qua nếu trình duyệt chặn localStorage
    }
  }

  function addCartItem(cart, item) {
    const clean = normalizeCartItem(item);
    const next = Array.isArray(cart) ? cart.map((x) => ({ ...x })) : [];
    if (!clean) return next;
    const existing = next.find((x) => x.MaThuoc === clean.MaThuoc);
    if (existing) {
      existing.SoLuong += clean.SoLuong;
      existing.DonGia = clean.DonGia;
      existing.TenThuoc = clean.TenThuoc;
      existing.DonViTinh = clean.DonViTinh;
      existing.LaThuocKeDon = clean.LaThuocKeDon;
    } else {
      next.push(clean);
    }
    return next;
  }

  function updateCartItemQty(cart, maThuoc, nextQty) {
    const id = parseInt(maThuoc, 10);
    const qty = parseInt(nextQty, 10);
    const list = Array.isArray(cart) ? cart.map((x) => ({ ...x })) : [];
    if (!Number.isFinite(id) || id <= 0) return list;
    if (!Number.isFinite(qty) || qty <= 0) {
      return list.filter((x) => x.MaThuoc !== id);
    }
    return list.map((x) => (x.MaThuoc === id ? { ...x, SoLuong: qty } : x));
  }

  function removeCartItem(cart, maThuoc) {
    const id = parseInt(maThuoc, 10);
    return (Array.isArray(cart) ? cart : []).filter((x) => x.MaThuoc !== id);
  }

  function getCartTotal(cart) {
    return (Array.isArray(cart) ? cart : []).reduce(
      (sum, it) => sum + Number(it.DonGia || 0) * Number(it.SoLuong || 0),
      0
    );
  }

  function getCartCount(cart) {
    return (Array.isArray(cart) ? cart : []).reduce(
      (sum, it) => sum + Number(it.SoLuong || 0),
      0
    );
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
    CART_META_KEY,
    normalizeCartItem,
    loadCart,
    saveCart,
    clearCart,
    loadCartMeta,
    saveCartMeta,
    clearCartMeta,
    addCartItem,
    updateCartItemQty,
    removeCartItem,
    getCartTotal,
    getCartCount,
    previewFefo,
    checkout,
    getInvoices,
    getInvoiceDetail,
    lookupCustomer,
  };
})();