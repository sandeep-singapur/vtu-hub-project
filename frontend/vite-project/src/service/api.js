import axios from "axios";

const productionApi = "https://vtuhub-backend.onrender.com/api";
const configuredBaseURL = import.meta.env.VITE_API_BASE_URL?.replace(/\/+$/, "");
const baseURL = configuredBaseURL || (import.meta.env.PROD ? productionApi : "/api");

const api = axios.create({ baseURL });

api.interceptors.request.use((config) => {
    const access = sessionStorage.getItem("access");
    if (access) config.headers.Authorization = `Bearer ${access}`;
    return config;
});

let refreshRequest;
api.interceptors.response.use(
    (response) => response,
    async (error) => {
        const request = error.config;
        const isAuthRequest = /\/(token|login|google-login|create|register\/|refresh)\//.test(request?.url || "");
        if (error.response?.status !== 401 || !request || request._retried || isAuthRequest) {
            return Promise.reject(error);
        }

        const refresh = sessionStorage.getItem("refresh");
        if (!refresh) return Promise.reject(error);

        request._retried = true;
        try {
            refreshRequest ||= api.post("/refresh/", { refresh });
            const { data } = await refreshRequest;
            sessionStorage.setItem("access", data.access);
            request.headers.Authorization = `Bearer ${data.access}`;
            return api(request);
        } catch (refreshError) {
            sessionStorage.removeItem("access");
            sessionStorage.removeItem("refresh");
            window.dispatchEvent(new Event("authChange"));
            return Promise.reject(refreshError);
        } finally {
            refreshRequest = undefined;
        }
    },
);

export const getErrorMessage = (error, fallback = "Something went wrong. Please try again.") => {
    const data = error?.response?.data;
    if (typeof data === "string") return data;
    if (data?.detail) return data.detail;
    if (data && typeof data === "object") {
        return Object.entries(data)
            .flatMap(([field, messages]) => (Array.isArray(messages) ? messages : [messages]).map((message) => `${field}: ${message}`))
            .join(" ");
    }
    return error?.message || fallback;
};

export default api;
