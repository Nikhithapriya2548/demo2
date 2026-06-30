import axios from "axios";

const apiBaseUrl = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

export const apiClient = axios.create({
  baseURL: `${apiBaseUrl}/api/v1`,
  headers: {
    "Content-Type": "application/json",
  },
});

let refreshPromise: Promise<string> | null = null;

apiClient.interceptors.request.use((config) => {
  const token = sessionStorage.getItem("cable_sim_access_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;
    if (!originalRequest || originalRequest._retry) {
      return Promise.reject(error);
    }

    const isUnauthorized = error.response?.status === 401;
    const isAuthEndpoint = originalRequest.url?.includes("/auth/login")
      || originalRequest.url?.includes("/auth/register")
      || originalRequest.url?.includes("/auth/refresh");

    if (!isUnauthorized || isAuthEndpoint) {
      return Promise.reject(error);
    }

    originalRequest._retry = true;

    if (!refreshPromise) {
      refreshPromise = (async () => {
        const refreshToken = sessionStorage.getItem("cable_sim_refresh_token");
        if (!refreshToken) {
          throw new Error("Missing refresh token");
        }

        const { data } = await axios.post<{ access_token: string; refresh_token: string }>(
          `${apiBaseUrl}/api/v1/auth/refresh`,
          { refresh_token: refreshToken },
        );

        sessionStorage.setItem("cable_sim_access_token", data.access_token);
        sessionStorage.setItem("cable_sim_refresh_token", data.refresh_token);
        return data.access_token;
      })().finally(() => {
        refreshPromise = null;
      });
    }

    try {
      const accessToken = await refreshPromise;
      originalRequest.headers.Authorization = `Bearer ${accessToken}`;
      return apiClient(originalRequest);
    } catch (refreshError) {
      sessionStorage.removeItem("cable_sim_access_token");
      sessionStorage.removeItem("cable_sim_refresh_token");
      return Promise.reject(refreshError);
    }
  },
);

declare module "axios" {
  export interface AxiosRequestConfig {
    _retry?: boolean;
  }
}
