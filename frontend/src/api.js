import axios from "axios";

export const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000/api";

const api = axios.create({ baseURL: API_URL });

// Attach the JWT access token to every request
api.interceptors.request.use((config) => {
  const token = localStorage.getItem("access");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// When the access token expires, use the refresh token once and retry
let refreshPromise = null;
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config;
    const refresh = localStorage.getItem("refresh");
    if (error.response?.status === 401 && original && !original._retry && refresh) {
      original._retry = true;
      try {
        refreshPromise = refreshPromise || axios.post(`${API_URL}/auth/refresh/`, { refresh });
        const { data } = await refreshPromise;
        refreshPromise = null;
        localStorage.setItem("access", data.access);
        original.headers.Authorization = `Bearer ${data.access}`;
        return api(original);
      } catch {
        refreshPromise = null;
        localStorage.removeItem("access");
        localStorage.removeItem("refresh");
        window.dispatchEvent(new Event("auth:logout"));
        delete original.headers.Authorization;
        return api(original);
      }
    }
    return Promise.reject(error);
  }
);

// Turn a Django REST Framework error response into one readable sentence
export function errorMessage(err, fallback = "Something went wrong. Please try again.") {
  if (!err?.response) {
    return "Cannot reach the server. Is the Django backend running on http://127.0.0.1:8000 ?";
  }
  const data = err.response.data;
  if (!data || typeof data === "string") return fallback;
  if (data.detail) return data.detail;
  const parts = [];
  for (const [field, value] of Object.entries(data)) {
    const msg = Array.isArray(value) ? value.join(" ") : typeof value === "object" ? JSON.stringify(value) : String(value);
    parts.push(field === "non_field_errors" ? msg : `${field.replace(/_/g, " ")}: ${msg}`);
  }
  return parts.join(" ") || fallback;
}

export default api;
