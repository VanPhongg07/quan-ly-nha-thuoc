window.QLNT_FEFO = {
  async checkout(items, options = {}) {
    const token =
      (window.QLNT_AUTH && typeof window.QLNT_AUTH.getToken === "function"
        ? window.QLNT_AUTH.getToken()
        : localStorage.getItem("access_token") || localStorage.getItem("token") || "");
    const apiBase =
      (window.CONFIG && window.CONFIG.API_BASE_URL) || ((window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1") ? "http://127.0.0.1:8000/api" : "");

    const res = await fetch(`${apiBase}/ban-hang/fefo`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: JSON.stringify({
        ma_khach_hang: options.maKhachHang || null,
        ghi_chu: options.ghiChu || "BĂ¡n láº» FEFO",
        items,
      }),
    });

    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      throw new Error(data.detail || data.message || `Lá»—i thanh toĂ¡n (HTTP ${res.status})`);
    }
    return data;
  },
};