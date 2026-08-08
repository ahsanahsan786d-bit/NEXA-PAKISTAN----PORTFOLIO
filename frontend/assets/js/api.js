/**
 * Thin fetch wrapper for the Portfolio API.
 * Centralized here so every page (public site + admin) talks to the backend
 * the same way, with consistent error handling and auth header injection.
 */
(function (window) {
  // Auto-detects the API origin: same-origin in production (API and frontend
  // served together / reverse-proxied), or localhost:5000 during local dev
  // when the frontend is opened straight from the filesystem or a static server.
  function resolveApiBase() {
    if (window.__API_BASE__) return window.__API_BASE__;
    const { protocol, hostname, port } = window.location;
    if (hostname === "localhost" || hostname === "127.0.0.1") {
      return `${protocol}//${hostname}:5000`;
    }
    return ""; // same-origin
  }

  const API_BASE = resolveApiBase();
  const TOKEN_KEY = "portfolio_admin_token";

  function getToken() {
    return localStorage.getItem(TOKEN_KEY);
  }
  function setToken(token) {
    if (token) localStorage.setItem(TOKEN_KEY, token);
    else localStorage.removeItem(TOKEN_KEY);
  }

  async function request(path, { method = "GET", body, auth = false, isForm = false } = {}) {
    const headers = {};
    if (!isForm) headers["Content-Type"] = "application/json";
    // Attach the token whenever we have one — harmless on public endpoints,
    // and lets "optional auth" endpoints (e.g. draft projects) reveal more
    // to a logged-in admin without every call site needing to opt in.
    const token = getToken();
    if (token) headers["Authorization"] = `Bearer ${token}`;

    let res;
    try {
      res = await fetch(`${API_BASE}${path}`, {
        method,
        headers,
        body: isForm ? body : body !== undefined ? JSON.stringify(body) : undefined,
      });
    } catch (networkErr) {
      throw { error: "network_error", message: "Could not reach the server. Is the API running?" };
    }

    let data = null;
    try {
      data = await res.json();
    } catch (_) {
      /* empty body, fine for e.g. 204 */
    }

    if (!res.ok) {
      throw data || { error: "unknown_error", message: `Request failed (${res.status})` };
    }
    return data;
  }

  window.PortfolioAPI = {
    getToken,
    setToken,
    isLoggedIn: () => !!getToken(),
    logout: () => setToken(null),

    // public
    getProfile: () => request("/api/profile"),
    getSkills: () => request("/api/skills"),
    getProjects: (category) => request(`/api/projects${category && category !== "All" ? `?category=${encodeURIComponent(category)}` : ""}`),
    getExperience: () => request("/api/experience"),
    getCertificates: () => request("/api/certificates"),
    submitContact: (payload) => request("/api/contact", { method: "POST", body: payload }),

    // auth
    login: (email, password) => request("/api/auth/login", { method: "POST", body: { email, password } }),
    me: () => request("/api/auth/me", { auth: true }),
    changePassword: (current_password, new_password) =>
      request("/api/auth/password", { method: "PATCH", body: { current_password, new_password }, auth: true }),

    // admin: profile
    updateProfile: (payload) => request("/api/profile", { method: "PUT", body: payload, auth: true }),

    // admin: projects
    createProject: (payload) => request("/api/projects", { method: "POST", body: payload, auth: true }),
    updateProject: (id, payload) => request(`/api/projects/${id}`, { method: "PUT", body: payload, auth: true }),
    deleteProject: (id) => request(`/api/projects/${id}`, { method: "DELETE", auth: true }),

    // admin: skills
    createSkill: (payload) => request("/api/skills", { method: "POST", body: payload, auth: true }),
    updateSkill: (id, payload) => request(`/api/skills/${id}`, { method: "PUT", body: payload, auth: true }),
    deleteSkill: (id) => request(`/api/skills/${id}`, { method: "DELETE", auth: true }),

    // admin: experience
    createExperience: (payload) => request("/api/experience", { method: "POST", body: payload, auth: true }),
    updateExperience: (id, payload) => request(`/api/experience/${id}`, { method: "PUT", body: payload, auth: true }),
    deleteExperience: (id) => request(`/api/experience/${id}`, { method: "DELETE", auth: true }),

    // admin: certificates
    createCertificate: (payload) => request("/api/certificates", { method: "POST", body: payload, auth: true }),
    updateCertificate: (id, payload) => request(`/api/certificates/${id}`, { method: "PUT", body: payload, auth: true }),
    deleteCertificate: (id) => request(`/api/certificates/${id}`, { method: "DELETE", auth: true }),

    // admin: messages
    getMessages: () => request("/api/contact", { auth: true }),
    markMessageRead: (id) => request(`/api/contact/${id}/read`, { method: "PATCH", auth: true }),
    deleteMessage: (id) => request(`/api/contact/${id}`, { method: "DELETE", auth: true }),

    // admin: uploads
    uploadFile: (file, kind = "image") => {
      const form = new FormData();
      form.append("file", file);
      form.append("kind", kind);
      return request("/api/uploads", { method: "POST", body: form, auth: true, isForm: true });
    },

    API_BASE,
  };
})(window);
