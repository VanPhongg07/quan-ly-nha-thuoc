const API_BASE_URL = localStorage.getItem("api_base_url") ||
  ((window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1")
    ? "http://localhost:5000/api"
    : "");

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
    alert("PhiĂªn Ä‘Äƒng nháº­p háº¿t háº¡n hoáº·c báº¡n khĂ´ng cĂ³ quyá»n truy cáº­p!");
    const authErr = new Error("Unauthorized");
    authErr.status = response.status;
    throw authErr;
  }

  if (!response.ok) {
    const errData = await response.json().catch(() => ({}));
    const detail = Array.isArray(errData.detail)
      ? errData.detail.map(item => item.msg).join("; ")
      : errData.detail;
    const err = new Error(detail || errData.message || `Lá»—i HTTP ${response.status}`);
    err.status = response.status;
    throw err;
  }

  return await response.json();
}

async function apiRequest(endpoint, options = {}) {
  try {
    return await _fetchApi(endpoint, options);
  } catch (error) {
    console.warn(`[Offline/Demo Mode] KhĂ´ng káº¿t ná»‘i Ä‘Æ°á»£c ${endpoint}:`, error.message);
    return null; // Tráº£ vá» null Ä‘á»ƒ UI dĂ¹ng dá»¯ liá»‡u máº«u khi chÆ°a báº­t Backend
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
