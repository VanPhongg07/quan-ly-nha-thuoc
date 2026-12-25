(function () {
  const pathname = window.location.pathname.replace(/\\/g, "/");
  const isInPagesDir = pathname.includes("/pages/");
  const isLoginPage = pathname.endsWith("/login.html");
  const loginUrl = isInPagesDir ? "./login.html" : "./pages/login.html";
  const fallbackHomeUrl = isInPagesDir ? "../index.html" : "./index.html";

  const ADMIN_ONLY_PAGES = ["bao_cao.html", "nha_cung_cap.html"];

  function getToken() {
    return (
      localStorage.getItem("access_token") ||
      localStorage.getItem("token") ||
      localStorage.getItem("qlnt_token") ||
      sessionStorage.getItem("access_token") ||
      sessionStorage.getItem("token") ||
      sessionStorage.getItem("qlnt_token") ||
      ""
    );
  }

  function getCurrentUser() {
    const raw =
      localStorage.getItem("user") ||
      localStorage.getItem("currentUser") ||
      localStorage.getItem("qlnt_user") ||
      sessionStorage.getItem("user") ||
      sessionStorage.getItem("qlnt_user");
    if (!raw) return null;
    try {
      return JSON.parse(raw);
    } catch {
      return null;
    }
  }

  function normalizeRole(user) {
    const rawRole = String(
      user?.VaiTro || user?.vai_tro || user?.role || ""
    )
      .trim()
      .toLowerCase();

    if (
      rawRole.includes("admin") ||
      rawRole.includes("quanly") ||
      rawRole.includes("quản lý") ||
      rawRole.includes("quan_tri") ||
      rawRole.includes("quản trị") ||
      rawRole.includes("chu") ||
      rawRole.includes("chủ")
    ) {
      return "admin";
    }

    if (
      rawRole.includes("nhan_vien") ||
      rawRole.includes("nhân viên") ||
      rawRole.includes("staff") ||
      rawRole.includes("duoc_si") ||
      rawRole.includes("dược sĩ") ||
      rawRole.includes("duocsi")
    ) {
      return "staff";
    }

    return rawRole || "staff";
  }

  function logout() {
    localStorage.removeItem("access_token");
    localStorage.removeItem("token");
    localStorage.removeItem("qlnt_token");
    localStorage.removeItem("user");
    localStorage.removeItem("currentUser");
    localStorage.removeItem("qlnt_user");
    sessionStorage.removeItem("qlnt_token");
    sessionStorage.removeItem("qlnt_user");
    sessionStorage.clear();
    window.location.href = loginUrl;
  }

  // Chưa đăng nhập và không ở login.html -> chuyển về trang đăng nhập
  if (!isLoginPage && !getToken()) {
    window.location.replace(loginUrl);
    return;
  }

  const currentUser = getCurrentUser();
  const currentRole = normalizeRole(currentUser);
  const isAdmin = currentRole === "admin";

  // Chặn truy cập trực tiếp các trang chỉ dành cho Admin
  const isAdminPage = ADMIN_ONLY_PAGES.some((page) => pathname.endsWith(`/${page}`));
  if (!isLoginPage && getToken() && isAdminPage && !isAdmin) {
    window.location.replace(fallbackHomeUrl);
    return;
  }

  function hasRole(allowedRoles) {
    if (!Array.isArray(allowedRoles) || allowedRoles.length === 0) return true;
    const normalized = allowedRoles.map((r) => String(r).trim().toLowerCase());
    if (normalized.includes("admin") && isAdmin) return true;
    return normalized.includes(currentRole);
  }

  function requireRole(allowedRoles, redirectTo) {
    if (!hasRole(allowedRoles)) {
      window.location.replace(redirectTo || fallbackHomeUrl);
      return false;
    }
    return true;
  }

  function applyRolePermissions(root = document) {
    root.querySelectorAll("[data-admin-only='1']").forEach((el) => {
      el.style.display = isAdmin ? "" : "none";
    });

    root.querySelectorAll("[data-staff-only='1']").forEach((el) => {
      el.style.display = !isAdmin ? "" : "none";
    });

    root.querySelectorAll("[data-role]").forEach((el) => {
      const roles = String(el.dataset.role || "")
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean);
      el.style.display = hasRole(roles) ? "" : "none";
    });
  }

  window.QLNT_AUTH = {
    getToken,
    getCurrentUser,
    logout,
    loginUrl,
  };

  window.QLNT_ROLE = {
    getRole: () => currentRole,
    isAdmin: () => isAdmin,
    isStaff: () => currentRole === "staff",
    hasRole,
    requireRole,
    applyRolePermissions,
  };

  document.addEventListener("DOMContentLoaded", () => {
    const user = getCurrentUser();
    const userBadge = document.getElementById("header-user-info");
    const loginLink = document.getElementById("header-login-link");
    const logoutBtn = document.getElementById("header-logout-btn");

    if (getToken()) {
      if (userBadge) {
        const displayName =
          user?.HoTen ||
          user?.ho_ten ||
          user?.TenDangNhap ||
          user?.username ||
          "Người dùng";
        const roleLabel = isAdmin ? "Admin" : "Nhân viên";
        userBadge.textContent = `${displayName} (${roleLabel})`;
        userBadge.style.display = "inline";
      }
      if (loginLink) loginLink.style.display = "none";
      if (logoutBtn) {
        logoutBtn.style.display = "inline";
        logoutBtn.addEventListener("click", (e) => {
          e.preventDefault();
          logout();
        });
      }
    }

    applyRolePermissions(document);
  });
})();