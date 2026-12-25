(function () {
  function getSessionUser() {
    try {
      return JSON.parse(localStorage.getItem("qlnt_user") || "{}");
    } catch {
      return {};
    }
  }

  function isAdminRole(role) {
    return role === "Admin" || role === "QuanLy";
  }

  window.QLNT_AUTH = {
    getUser: getSessionUser,
    isAdmin: () => isAdminRole(getSessionUser().role || getSessionUser().VaiTro),
    headers(extra = {}) {
      const u = getSessionUser();
      return {
        "Content-Type": "application/json",
        "X-Role": u.role || u.VaiTro || "NhanVien",
        "X-User-Id": String(u.id || u.MaND || 1),
        ...extra,
      };
    },
    applyRoleUI() {
      const admin = this.isAdmin();
      document.querySelectorAll('[data-admin-only="1"]').forEach((el) => {
        el.classList.toggle("d-none", !admin);
        if ("disabled" in el) el.disabled = !admin;
      });
    },
  };

  window.QLNT_POS_LOYALTY = {
    async checkoutWithAccount(chiTiet, khachHangForm, donBacSi = "") {
      const payload = {
        ThongTinDonBacSi: donBacSi || null,
        ChiTiet: chiTiet,
        KhachHang: khachHangForm && khachHangForm.SoDienThoai
          ? {
              HoTen: khachHangForm.HoTen || "",
              SoDienThoai: khachHangForm.SoDienThoai,
              MatKhau: khachHangForm.MatKhau || "",
              TaoTaiKhoanMoi: Boolean(khachHangForm.TaoTaiKhoanMoi),
            }
          : null,
      };
      const apiBase = window.CONFIG && window.CONFIG.API_BASE_URL;
      if (!apiBase) throw new Error("Chức năng POS tích điểm cần kết nối Backend.");
      const res = await fetch(`${apiBase}/pos/ban-hang-tich-diem`, {
        method: "POST",
        headers: window.QLNT_AUTH.headers(),
        body: JSON.stringify(payload),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Chốt đơn thất bại");
      return data;
    },
  };

  document.addEventListener("DOMContentLoaded", () => window.QLNT_AUTH.applyRoleUI());
})();