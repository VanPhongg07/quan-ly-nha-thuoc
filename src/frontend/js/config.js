const isLocalHost = ["localhost", "127.0.0.1"].includes(window.location.hostname);
const deployedApiBase = String(window.QLNT_API_BASE_URL || "").trim();
const configuredApiBase =
    deployedApiBase ||
    localStorage.getItem("qlnt_api_base_url") ||
    localStorage.getItem("api_base_url") ||
    "";
const isLoopbackApi = /^https?:\/\/(?:localhost|127\.0\.0\.1)(?::\d+)?(?:\/|$)/i.test(configuredApiBase);

if (deployedApiBase) {
    localStorage.setItem("qlnt_api_base_url", deployedApiBase);
}

const CONFIG = {
    API_BASE_URL: configuredApiBase && (isLocalHost || !isLoopbackApi)
        ? configuredApiBase
        : isLocalHost
            ? "http://127.0.0.1:8000/api"
            : ""
};
window.CONFIG = CONFIG;

function getAuthToken() {
    return (
        localStorage.getItem("access_token") ||
        localStorage.getItem("token") ||
        localStorage.getItem("qlnt_token") ||
        ""
    );
}

function getCurrentUser() {
    try {
        const raw = localStorage.getItem("user") || localStorage.getItem("qlnt_user");
        return raw ? JSON.parse(raw) : { TenDangNhap: "", HoTen: "", VaiTro: "DuocSi" };
    } catch {
        return { TenDangNhap: "", HoTen: "", VaiTro: "DuocSi" };
    }
}

function logoutToLogin() {
    localStorage.removeItem("access_token");
    localStorage.removeItem("token");
    localStorage.removeItem("user");
    localStorage.removeItem("qlnt_token");
    localStorage.removeItem("qlnt_user");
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
