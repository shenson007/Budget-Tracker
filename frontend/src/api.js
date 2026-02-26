const BASE = 'http://localhost:8000';

async function req(method, path, body) {
  const res = await fetch(`${BASE}${path}`, {
    method,
    headers: { 'Content-Type': 'application/json' },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || `HTTP ${res.status}`);
  }
  return res.json();
}

export const api = {
  // Dashboard
  getDashboard: () => req('GET', '/api/dashboard/summary'),

  // Budgets
  getBudgets: () => req('GET', '/api/budgets/'),
  seedBudgets: () => req('POST', '/api/budgets/seed'),
  createBudget: (data) => req('POST', '/api/budgets/', data),
  updateBudget: (id, data) => req('PUT', `/api/budgets/${id}`, data),
  deleteBudget: (id) => req('DELETE', `/api/budgets/${id}`),
  getBudgetSummary: (id) => req('GET', `/api/budgets/${id}/summary`),

  // Accounts
  getAccounts: () => req('GET', '/api/accounts/'),
  createAccount: (data) => req('POST', '/api/accounts/', data),
  updateAccount: (id, data) => req('PUT', `/api/accounts/${id}`, data),
  deleteAccount: (id) => req('DELETE', `/api/accounts/${id}`),

  // Categories
  getCategories: () => req('GET', '/api/categories/'),
  seedCategories: () => req('POST', '/api/categories/seed'),
  createCategory: (data) => req('POST', '/api/categories/', data),
  updateCategory: (id, data) => req('PUT', `/api/categories/${id}`, data),
  deleteCategory: (id) => req('DELETE', `/api/categories/${id}`),

  // Review queue
  getQueue: () => req('GET', '/api/transactions/queue'),
  getQueueCount: () => req('GET', '/api/transactions/queue/count'),
  reviewTransaction: (id, data) => req('POST', `/api/transactions/${id}/review`, data),

  // Transactions
  getTransactions: (params = {}) => {
    const qs = new URLSearchParams(
      Object.fromEntries(Object.entries(params).filter(([, v]) => v != null))
    ).toString();
    return req('GET', `/api/transactions/${qs ? '?' + qs : ''}`);
  },
  createTransaction: (data) => req('POST', '/api/transactions/', data),
  updateTransaction: (id, data) => req('PUT', `/api/transactions/${id}`, data),
  deleteTransaction: (id) => req('DELETE', `/api/transactions/${id}`),
};
