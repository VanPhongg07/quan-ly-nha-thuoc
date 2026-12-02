const API_BASE_URL = "http://localhost:5000/api";

async function apiRequest(endpoint, options = {}) {
  const token = localStorage.getItem("access_token") || "demo-jwt-token";

  const headers = {
    "Content-Type": "application/json",
    "Authorization": `Bearer ${token}`,
    ...(options.headers || {})
  };

  try {
    const response = await fetch(`${API_BASE_URL}${endpoint}`, {
      ...options,
      headers
    });

    if (response.status === 401 || response.status === 403) {
      alert("Phiên đăng nhập hết hạn hoặc bạn không có quyền truy cập!");
      // window.location.href = "login.html";
      throw new Error("Unauthorized");
    }

    if (!response.ok) {
      const errData = await response.json().catch(() => ({}));
      throw new Error(errData.message || `Lỗi HTTP ${response.status}`); }  return await response.json(); } catch (error) { console.warn(`[Offline/Demo Mode] Không kết nối được ${endpoint}:`, error.message);
    return null; // Trả về null để UI dùng dữ liệu mẫu khi chưa bật Backend
  }
}
