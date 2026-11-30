const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000/api/v1";

export function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("slbm_token");
}

export function setToken(token: string) {
  if (typeof window !== "undefined") {
    localStorage.setItem("slbm_token", token);
  }
}

export function removeToken() {
  if (typeof window !== "undefined") {
    localStorage.removeItem("slbm_token");
    localStorage.removeItem("slbm_user");
  }
}

export function getCurrentUser() {
  if (typeof window === "undefined") return null;
  const user = localStorage.getItem("slbm_user");
  return user ? JSON.parse(user) : null;
}

export function setCurrentUser(user: any) {
  if (typeof window !== "undefined") {
    localStorage.setItem("slbm_user", JSON.stringify(user));
  }
}

function toQueryString(params?: Record<string, any>): string {
  if (!params) return "";
  const cleaned: Record<string, string> = {};
  for (const [key, val] of Object.entries(params)) {
    if (val !== undefined && val !== null && val !== "" && val !== "undefined" && val !== "null") {
      cleaned[key] = String(val);
    }
  }
  const q = new URLSearchParams(cleaned).toString();
  return q ? `?${q}` : "";
}

async function request<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
  const token = getToken();
  const headers: Record<string, string> = {
    ...(options.headers as Record<string, string>),
  };

  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  if (!(options.body instanceof FormData) && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }

  const res = await fetch(`${API_BASE}${endpoint}`, {
    ...options,
    headers,
  });

  if (!res.ok) {
    let errMessage = `Error ${res.status}: ${res.statusText}`;
    try {
      const errData = await res.json();
      if (errData.detail) {
        errMessage = typeof errData.detail === "string" ? errData.detail : JSON.stringify(errData.detail);
      }
    } catch (_) {}
    throw new Error(errMessage);
  }

  return res.json() as Promise<T>;
}

export const api = {
  // Auth
  login: (data: any) => request<any>("/auth/login", { method: "POST", body: JSON.stringify(data) }),
  register: (data: any) => request<any>("/auth/register", { method: "POST", body: JSON.stringify(data) }),
  googleAuth: (data: any) => request<any>("/auth/google", { method: "POST", body: JSON.stringify(data) }),
  getMe: () => request<any>("/auth/me"),
  forgotPassword: (data: any) => request<any>("/auth/forgot-password", { method: "POST", body: JSON.stringify(data) }),

  // Dashboard
  getDashboardOverview: () => request<any>("/dashboard/overview"),

  // Clients
  listClients: (params?: { search?: string; status?: string }) => {
    return request<any[]>(`/clients${toQueryString(params)}`);
  },
  createClient: (data: any) => request<any>("/clients", { method: "POST", body: JSON.stringify(data) }),
  getClientDetails: (id: string) => request<any>(`/clients/${id}`),
  updateClient: (id: string, data: any) => request<any>(`/clients/${id}`, { method: "PUT", body: JSON.stringify(data) }),
  archiveClient: (id: string) => request<any>(`/clients/${id}`, { method: "DELETE" }),

  // Portfolio
  previewUpload: (formData: FormData) => request<any>("/portfolio/preview", { method: "POST", body: formData }),
  confirmUpload: (formData: FormData) => request<any>("/portfolio/confirm", { method: "POST", body: formData }),
  listHoldings: (params?: { client_id?: string; symbol?: string; search?: string }) => {
    return request<any[]>(`/portfolio/holdings${toQueryString(params)}`);
  },
  addHolding: (data: any) => request<any>("/portfolio/holdings", { method: "POST", body: JSON.stringify(data) }),
  updateHolding: (id: string, data: any) => request<any>(`/portfolio/holdings/${id}`, { method: "PUT", body: JSON.stringify(data) }),
  deleteHolding: (id: string) => request<any>(`/portfolio/holdings/${id}`, { method: "DELETE" }),
  purgeDemoData: () => request<any>("/portfolio/purge-demo-data", { method: "POST" }),
  listUploadHistory: () => request<any[]>("/portfolio/uploads/history"),
  getTemplateUrl: () => `${API_BASE}/portfolio/template`,

  // Market Watch
  getMarketWatch: (params?: { series?: string; symbol?: string; search?: string }) => {
    return request<any[]>(`/market/watch${toQueryString(params)}`);
  },
  getFreshness: () => request<any>("/market/freshness"),
  listSecurities: () => request<any[]>("/market/securities"),

  // Scanner
  getSeriesB: (params?: any) => {
    return request<any[]>(`/scanner/series-b${toQueryString(params)}`);
  },
  scanOpportunities: (filters: any) => request<any[]>("/scanner/opportunities", { method: "POST", body: JSON.stringify(filters) }),

  // Liquidity
  listLiquidity: (params?: any) => {
    return request<any[]>(`/liquidity${toQueryString(params)}`);
  },
  getSymbolLiquidity: (symbol: string) => request<any>(`/liquidity/${symbol}`),

  // Alerts
  listAlerts: (params?: any) => {
    return request<any[]>(`/alerts${toQueryString(params)}`);
  },
  markAlertRead: (id: string) => request<any>(`/alerts/${id}/read`, { method: "POST" }),
  markAllAlertsRead: (clientId?: string) => request<any>(`/alerts/read-all${clientId ? `?client_id=${clientId}` : ""}`, { method: "POST" }),
  getNotificationPreferences: () => request<any>("/alerts/preferences"),
  updateNotificationPreferences: (data: any) => request<any>("/alerts/preferences", { method: "PUT", body: JSON.stringify(data) }),
  getAlertsExportUrl: (clientId?: string) => `${API_BASE}/alerts/export${clientId ? `?client_id=${clientId}` : ""}`,

  // Calendar
  getTwoMonthCalendar: () => request<any[]>("/calendar/two-month"),

  // Calculator
  calculateLendingIncome: (data: any) => request<any>("/calculator/calculate", { method: "POST", body: JSON.stringify(data) }),

  // Reports
  getReportDownloadUrl: (reportType: string, format: string, clientId?: string) => {
    let url = `${API_BASE}/reports/download?report_type=${reportType}&format=${format}`;
    if (clientId) url += `&client_id=${clientId}`;
    return url;
  },

  // Users
  listUsers: () => request<any[]>("/users"),
  updateUserRole: (userId: string, role: string) => request<any>(`/users/${userId}/role`, { method: "PUT", body: JSON.stringify({ role }) }),
};
