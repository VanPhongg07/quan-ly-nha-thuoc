const CONFIG = window.CONFIG = {
    API_BASE_URL: "https://chapter-screen-occurring-plays.trycloudflare.com/api"
};

function getAuthToken() {
    return localStorage.getItem("token") || "";
}

function getCurrentUser() {
    try {
        const raw = localStorage.getItem("user");
        return raw ? JSON.parse(raw) : { TenDangNhap: "", HoTen: "", VaiTro: "DuocSi" };
    } catch {
        return { TenDangNhap: "", HoTen: "", VaiTro: "DuocSi" };
    }
}

function logoutToLogin() {
    localStorage.removeItem("access_token");
    localStorage.removeItem("token");
    localStorage.removeItem("user");
    const inPagesFolder = window.location.pathname.includes("/pages/");
    window.location.href = inPagesFolder ? "login.html" : "pages/login.html";
}

function requireAuth() {
    if (!getAuthToken()) {
        logoutToLogin();
        return false;
    }
    return true;
}

function formatVND(amount) {
    const num = Number(amount || 0);
    return num.toLocaleString("vi-VN") + " đ";
}

async function apiFetch(endpoint, options = {}) {
    const token = getAuthToken();
    const headers = {
        "Content-Type": "application/json",
        ...(options.headers || {})
    };
    if (token) {
        headers["Authorization"] = `Bearer ${token}`;
    }

    const res = await fetch(`${CONFIG.API_BASE_URL}${endpoint}`, {
        ...options,
        headers
    });

    if (res.status === 401) {
        logoutToLogin();
        throw new Error("Phiên đăng nhập hết hạn hoặc không hợp lệ.");
    }

    let data = null;
    try {
        data = await res.json();
    } catch {
        data = null;
    }

    if (!res.ok) {
        const msg = (data && (data.detail || data.message)) || `Lỗi HTTP ${res.status}`;
        throw new Error(msg);
    }

    return data;
}
