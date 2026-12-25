const CONFIG = {
    API_BASE_URL: (window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1")
        ? "http://127.0.0.1:8000/api"
        : ""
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
    return num.toLocaleString("vi-VN") + " Ä‘";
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
        throw new Error("PhiĂªn Ä‘Äƒng nháº­p háº¿t háº¡n hoáº·c khĂ´ng há»£p lá»‡.");
    }

    let data = null;
    try {
        data = await res.json();
    } catch {
        data = null;
    }

    if (!res.ok) {
        const msg = (data && (data.detail || data.message)) || `Lá»—i HTTP ${res.status}`;
        throw new Error(msg);
    }

    return data;
}