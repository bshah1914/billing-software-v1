import axios from 'axios';

const api = axios.create({
  baseURL: process.env.REACT_APP_API_URL || 'http://localhost:8000/api/v1',
  headers: {
    'Content-Type': 'application/json',
  },
});

api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('access_token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('access_token');
      localStorage.removeItem('refresh_token');
      localStorage.removeItem('user');
      if (window.location.pathname !== '/login') {
        window.location.href = '/login';
      }
    }
    return Promise.reject(error);
  }
);

export const authAPI = {
  login: (data) => api.post('/auth/login', data),
  signup: (data) => api.post('/auth/signup', data),
  forgotPassword: (data) => api.post('/auth/forgot-password', data),
  resetPassword: (data) => api.post('/auth/reset-password', data),
  getProfile: () => api.get('/auth/me'),
};

export const companiesAPI = {
  getCompany: () => api.get('/companies/me'),
  updateCompany: (data) => api.put('/companies/me', data),
  getStats: () => api.get('/companies/me/stats'),
};

export const clientsAPI = {
  list: (params) => api.get('/clients', { params }),
  create: (data) => api.post('/clients', data),
  get: (id) => api.get(`/clients/${id}`),
  update: (id, data) => api.put(`/clients/${id}`, data),
  delete: (id) => api.delete(`/clients/${id}`),
};

export const productsAPI = {
  list: (params) => api.get('/products', { params }),
  create: (data) => api.post('/products', data),
  get: (id) => api.get(`/products/${id}`),
  update: (id, data) => api.put(`/products/${id}`, data),
  delete: (id) => api.delete(`/products/${id}`),
};

export const invoicesAPI = {
  list: (params) => api.get('/invoices', { params }),
  create: (data) => api.post('/invoices', data),
  get: (id) => api.get(`/invoices/${id}`),
  update: (id, data) => api.put(`/invoices/${id}`, data),
  delete: (id) => api.delete(`/invoices/${id}`),
  send: (id) => api.post(`/invoices/${id}/send`),
  downloadPdf: (id, theme = 'classic') => api.get(`/invoices/${id}/pdf`, { params: { theme }, responseType: 'blob' }),
  pdfThemes: () => api.get('/invoices/pdf-themes'),
  getNextNumber: () => api.get('/invoices/next-number'),
  recordPayment: (id, data) => api.post(`/invoices/${id}/record-payment`, data),
  duplicate: (id) => api.post(`/invoices/${id}/duplicate`),
  shareWhatsapp: (id) => api.post(`/invoices/${id}/share-whatsapp`),
};

export const paymentsAPI = {
  list: (params) => api.get('/payments', { params }),
  create: (data) => api.post('/payments', data),
  get: (id) => api.get(`/payments/${id}`),
  update: (id, data) => api.put(`/payments/${id}`, data),
  delete: (id) => api.delete(`/payments/${id}`),
};

export const reportsAPI = {
  revenue: (params) => api.get('/reports/revenue', { params }),
  outstanding: (params) => api.get('/reports/outstanding', { params }),
  clientRevenue: (params) => api.get('/reports/client-revenue', { params }),
  gstSummary: (params) => api.get('/reports/gst-summary', { params }),
  aging: (params) => api.get('/reports/aging', { params }),
};

export const aiAPI = {
  generateInvoice: (data) => api.post('/ai/generate-invoice', data),
  chat: (data) => api.post('/ai/chat', data),
  predictions: () => api.get('/ai/predictions'),
  forecast: (params) => api.get('/ai/forecast', { params }),
  insights: () => api.get('/ai/insights'),
};

export const notificationsAPI = {
  list: (params) => api.get('/notifications', { params }),
  markRead: (id) => api.put(`/notifications/${id}/read`),
  markAllRead: () => api.put('/notifications/read-all'),
};

export const quotationsAPI = {
  list: (params) => api.get('/quotations', { params }),
  create: (data) => api.post('/quotations', data),
  get: (id) => api.get(`/quotations/${id}`),
  update: (id, data) => api.put(`/quotations/${id}`, data),
  delete: (id) => api.delete(`/quotations/${id}`),
  convertToInvoice: (id) => api.post(`/quotations/${id}/convert-to-invoice`),
};

export const creditNotesAPI = {
  list: (params) => api.get('/credit-notes', { params }),
  create: (data) => api.post('/credit-notes', data),
  get: (id) => api.get(`/credit-notes/${id}`),
  update: (id, data) => api.put(`/credit-notes/${id}`, data),
  delete: (id) => api.delete(`/credit-notes/${id}`),
  apply: (id) => api.post(`/credit-notes/${id}/apply`),
};

export const proformaAPI = {
  list: (params) => api.get('/proforma-invoices', { params }),
  create: (data) => api.post('/proforma-invoices', data),
  get: (id) => api.get(`/proforma-invoices/${id}`),
  update: (id, data) => api.put(`/proforma-invoices/${id}`, data),
  delete: (id) => api.delete(`/proforma-invoices/${id}`),
  convertToInvoice: (id) => api.post(`/proforma-invoices/${id}/convert-to-invoice`),
};

export const purchaseOrdersAPI = {
  list: (params) => api.get('/purchase-orders', { params }),
  create: (data) => api.post('/purchase-orders', data),
  get: (id) => api.get(`/purchase-orders/${id}`),
  update: (id, data) => api.put(`/purchase-orders/${id}`, data),
  delete: (id) => api.delete(`/purchase-orders/${id}`),
};

export const deliveryChallansAPI = {
  list: (params) => api.get('/delivery-challans', { params }),
  create: (data) => api.post('/delivery-challans', data),
  get: (id) => api.get(`/delivery-challans/${id}`),
  update: (id, data) => api.put(`/delivery-challans/${id}`, data),
  delete: (id) => api.delete(`/delivery-challans/${id}`),
};

export const expensesAPI = {
  list: (params) => api.get('/expenses', { params }),
  create: (data) => api.post('/expenses', data),
  get: (id) => api.get(`/expenses/${id}`),
  update: (id, data) => api.put(`/expenses/${id}`, data),
  delete: (id) => api.delete(`/expenses/${id}`),
  summary: (params) => api.get('/expenses/summary', { params }),
};

export const leadsAPI = {
  list: (params) => api.get('/leads', { params }),
  create: (data) => api.post('/leads', data),
  get: (id) => api.get(`/leads/${id}`),
  update: (id, data) => api.put(`/leads/${id}`, data),
  delete: (id) => api.delete(`/leads/${id}`),
  convert: (id) => api.post(`/leads/${id}/convert`),
  pipeline: () => api.get('/leads/pipeline'),
};

export const inventoryAPI = {
  list: (params) => api.get('/inventory', { params }),
  get: (id) => api.get(`/inventory/${id}`),
  adjust: (data) => api.post('/inventory/adjust', data),
  lowStock: () => api.get('/inventory/low-stock'),
  transactions: (params) => api.get('/inventory/transactions', { params }),
};

export const currenciesAPI = {
  list: () => api.get('/currencies'),
  updateRate: (code, rate) => api.put(`/currencies/${code}/rate`, { exchange_rate_to_inr: rate }),
};

export default api;
