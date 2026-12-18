import api from "./api";

export const getNotes = () => api.get("/noteslist/");
export const searchNotes = (params) => api.get("/notes/search/", { params });
export const getPopularNotes = () => api.get("/notes/popular/");
export const getMostDownloadedNotes = () => api.get("/notes/most-downloaded/");
export const getCatalog = () => api.get("/catalog/");
export const getModules = () => api.get("/modules/");
export const getModuleNotes = (moduleId) => api.get("/noteslist/", { params: { module: moduleId } });
export const getDashboard = () => api.get("/dashboard/");
export const getNote = (id) => api.get(`/notes/${id}/`);
export const openNote = (id) => api.get(`/notes/${id}/open/`, { responseType: "blob" });
export const downloadNote = (id) => api.get(`/download/${id}/`, { responseType: "blob" });
export const uploadNote = (data, onUploadProgress) => api.post("/uploadNote/", data, { onUploadProgress });
export const registerStudent = (data) => api.post("/create/", data);
export const verifyRegistrationOtp = (data) => api.post("/register/verify-otp/", data);
export const resendRegistrationOtp = (data) => api.post("/register/resend-otp/", data);
export const loginStudent = (data) => api.post("/token/", data);
export const loginWithGoogle = (credential) => api.post("/google-login/", { credential });
