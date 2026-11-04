import axios from "axios";
import {
  clearAuthData,
  getAccessToken,
  getRefreshToken,
  saveAuthData,
} from "../utils/authStorage";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL?.trim();

if (!API_BASE_URL) {
  throw new Error(
    "VITE_API_BASE_URL is required. Add it to frontend/.env.local before starting the app."
  );
}

const axiosInstance = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
  },
});

axiosInstance.interceptors.request.use(
  (config) => {
    const token = getAccessToken();

    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }

    return config;
  },
  (error) => Promise.reject(error)
);

axiosInstance.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;

    if (
      error.response?.status === 401 &&
      !originalRequest._retry &&
      getRefreshToken()
    ) {
      originalRequest._retry = true;

      try {
        const refresh = getRefreshToken();

        const response = await axios.post(`${API_BASE_URL}/accounts/token/refresh/`, {
          refresh,
        });

        const newAccess = response.data.access;
        const newRefresh = response.data.refresh || refresh;

        saveAuthData({
          access: newAccess,
          refresh: newRefresh,
          user: null,
        });

        originalRequest.headers.Authorization = `Bearer ${newAccess}`;

        return axiosInstance(originalRequest);
      } catch (refreshError) {
        clearAuthData();
        window.location.href = "/login";
        return Promise.reject(refreshError);
      }
    }

    return Promise.reject(error);
  }
);

export default axiosInstance;
