const API_BASE_URL = localStorage.getItem("api_base_url") || (window.CONFIG && window.CONFIG.API_BASE_URL) || "http://localhost:5000/api";

async function _fetchApi(endpoint, options = {}) {
  const token = localStorage.getItem("access_token") || "demo-jwt-token";

  const headers = {
    "Content-Type": "application/json",
    "Authorization": `Bearer ${token}`,
    ...(options.headers || {})
  };

  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    ...options,
    headers
  });

  if (response.status === 401 || response.status === 403) {
    alert("Phiên đăng nhập hết hạn hoặc bạn không có quyền truy cập!");
    const authErr = new Error("Unauthorized");
    authErr.status = response.status;
    throw authErr;
  }

  if (!response.ok) {
    const errData = await response.json().catch(() => ({}));
    const detail = Array.isArray(errData.detail)
      ? errData.detail.map(item => item.msg).join("; ")
      : errData.detail;
    const err = new Error(detail || errData.message || `Lỗi HTTP ${response.status}`);
    err.status = response.status;
    throw err;
  }

  return await response.json();
}

async function apiRequest(endpoint, options = {}) {
  try {
    return await _fetchApi(endpoint, options);
  } catch (error) {
    console.warn(`[Offline/Demo Mode] Không kết nối được ${endpoint}:`, error.message);
    return null; // Trả về null để UI dùng dữ liệu mẫu khi chưa bật Backend
  }
}

async function apiRequestStrict(endpoint, options = {}) {
  try {
    return await _fetchApi(endpoint, options);
  } catch (error) {
    if (error instanceof TypeError) {
      error.isNetworkError = true;
    }
    throw error;
  }
}
