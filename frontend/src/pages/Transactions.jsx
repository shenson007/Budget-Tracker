import { useEffect, useState } from 'react';
import { api } from '../api';

const fmt = (n) => new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' }).format(n);

function Modal({ title, onClose, children }) {
  return (
    <div className="fixed inset-0 bg-black/70 flex items-center justify-center z-50">
      <div className="bg-gray-900 border border-gray-700 rounded-xl w-full max-w-lg p-6">
        <div className="flex justify-between items-center mb-4">
          <h3 className="text-lg font-semibold text-white">{title}</h3>
          <button onClick={onClose} className="text-gray-400 hover:text-white text-xl">×</button>
        </div>
        {children}
      </div>
    </div>
  );
}

export default function Transactions() {
  const [transactions, setTransactions] = useState([]);
  const [accounts, setAccounts] = useState([]);
  const [categories, setCategories] = useState([]);
  const [budgets, setBudgets] = useState([]);
  const [showModal, setShowModal] = useState(false);
  const [editing, setEditing] = useState(null);
  const [filter, setFilter] = useState({ account_id: '', type: '', budget_id: '' });
  const [form, setForm] = useState({
    account_id: '', category_id: '', budget_id: '', amount: '', description: '',
    type: 'debit', date: new Date().toISOString().split('T')[0], notes: '',
  });
  const [error, setError] = useState('');

  const load = () => {
    const params = {};
    if (filter.account_id) params.account_id = filter.account_id;
    if (filter.type) params.type = filter.type;
    if (filter.budget_id) params.budget_id = filter.budget_id;
    api.getTransactions(params).then(setTransactions);
  };

  useEffect(() => {
    api.getAccounts().then(setAccounts);
    api.getCategories().then(setCategories);
    api.getBudgets().then(setBudgets);
  }, []);

  useEffect(() => { load(); }, [filter]);

  const openCreate = () => {
    setEditing(null);
    setForm({
      account_id: accounts[0]?.id || '',
      category_id: '',
      budget_id: '',
      amount: '',
      description: '',
      type: 'debit',
      date: new Date().toISOString().split('T')[0],
      notes: '',
    });
    setError('');
    setShowModal(true);
  };

  const openEdit = (tx) => {
    setEditing(tx);
    setForm({
      account_id: tx.account_id,
      category_id: tx.category_id || '',
      budget_id: tx.budget_id || '',
      amount: tx.amount,
      description: tx.description,
      type: tx.type,
      date: new Date(tx.date).toISOString().split('T')[0],
      notes: tx.notes || '',
    });
    setError('');
    setShowModal(true);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    try {
      const payload = {
        ...form,
        account_id: parseInt(form.account_id),
        category_id: form.category_id ? parseInt(form.category_id) : null,
        budget_id: form.budget_id ? parseInt(form.budget_id) : null,
        amount: parseFloat(form.amount),
        date: new Date(form.date).toISOString(),
      };
      if (editing) {
        await api.updateTransaction(editing.id, payload);
      } else {
        await api.createTransaction(payload);
      }
      setShowModal(false);
      load();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleDelete = async (id) => {
    if (!confirm('Delete this transaction?')) return;
    await api.deleteTransaction(id);
    load();
  };

  return (
    <div className="p-8 space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <h2 className="text-2xl font-bold text-white">Transactions</h2>
          <p className="text-gray-500 text-sm mt-1">{transactions.length} records</p>
        </div>
        <button onClick={openCreate} className="bg-indigo-600 hover:bg-indigo-700 text-white px-4 py-2 rounded-lg text-sm font-medium">
          + Add Transaction
        </button>
      </div>

      {/* Filters */}
      <div className="flex gap-3 flex-wrap">
        <select
          className="bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-white text-sm focus:outline-none focus:border-indigo-500"
          value={filter.budget_id}
          onChange={(e) => setFilter({ ...filter, budget_id: e.target.value })}
        >
          <option value="">All Budgets</option>
          {budgets.map((b) => <option key={b.id} value={b.id}>{b.icon} {b.name}</option>)}
        </select>
        <select
          className="bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-white text-sm focus:outline-none focus:border-indigo-500"
          value={filter.account_id}
          onChange={(e) => setFilter({ ...filter, account_id: e.target.value })}
        >
          <option value="">All Accounts</option>
          {accounts.map((a) => <option key={a.id} value={a.id}>{a.name}</option>)}
        </select>
        <select
          className="bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-white text-sm focus:outline-none focus:border-indigo-500"
          value={filter.type}
          onChange={(e) => setFilter({ ...filter, type: e.target.value })}
        >
          <option value="">All Types</option>
          <option value="debit">Expenses</option>
          <option value="credit">Income</option>
        </select>
      </div>

      {/* Table */}
      <div className="bg-gray-900 border border-gray-800 rounded-xl overflow-hidden">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-gray-800 text-gray-500 text-xs uppercase tracking-wider">
              <th className="text-left px-5 py-3">Description</th>
              <th className="text-left px-5 py-3">Budget</th>
              <th className="text-left px-5 py-3">Category</th>
              <th className="text-left px-5 py-3">Account</th>
              <th className="text-left px-5 py-3">Date</th>
              <th className="text-right px-5 py-3">Amount</th>
              <th className="px-5 py-3"></th>
            </tr>
          </thead>
          <tbody>
            {transactions.map((tx) => (
              <tr key={tx.id} className="border-b border-gray-800 last:border-0 hover:bg-gray-800/50 transition-colors">
                <td className="px-5 py-3 text-gray-200">{tx.description}</td>
                <td className="px-5 py-3">
                  {tx.budget ? (
                    <span className="inline-block text-xs px-2 py-0.5 rounded-full" style={{ background: tx.budget.color + '22', color: tx.budget.color }}>
                      {tx.budget.icon} {tx.budget.name}
                    </span>
                  ) : <span className="text-gray-600">—</span>}
                </td>
                <td className="px-5 py-3 text-gray-400">
                  {tx.category ? `${tx.category.icon} ${tx.category.name}` : <span className="text-gray-600">—</span>}
                </td>
                <td className="px-5 py-3 text-gray-400">{tx.account?.name}</td>
                <td className="px-5 py-3 text-gray-500">{new Date(tx.date).toLocaleDateString()}</td>
                <td className={`px-5 py-3 text-right font-semibold ${tx.type === 'debit' ? 'text-red-400' : 'text-green-400'}`}>
                  {tx.type === 'debit' ? '-' : '+'}{fmt(tx.amount)}
                </td>
                <td className="px-5 py-3">
                  <div className="flex gap-2 justify-end">
                    <button onClick={() => openEdit(tx)} className="text-gray-500 hover:text-white">✏️</button>
                    <button onClick={() => handleDelete(tx.id)} className="text-gray-500 hover:text-red-400">🗑️</button>
                  </div>
                </td>
              </tr>
            ))}
            {transactions.length === 0 && (
              <tr>
                <td colSpan={6} className="px-5 py-12 text-center text-gray-600">No transactions yet.</td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      {showModal && (
        <Modal title={editing ? 'Edit Transaction' : 'Add Transaction'} onClose={() => setShowModal(false)}>
          <form onSubmit={handleSubmit} className="space-y-4">
            {error && <p className="text-red-400 text-sm">{error}</p>}
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="text-xs text-gray-400 mb-1 block">Type</label>
                <select className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-white text-sm focus:outline-none focus:border-indigo-500"
                  value={form.type} onChange={(e) => setForm({ ...form, type: e.target.value })}>
                  <option value="debit">Expense</option>
                  <option value="credit">Income</option>
                </select>
              </div>
              <div>
                <label className="text-xs text-gray-400 mb-1 block">Amount</label>
                <input type="number" step="0.01" min="0" className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-white text-sm focus:outline-none focus:border-indigo-500"
                  value={form.amount} onChange={(e) => setForm({ ...form, amount: e.target.value })} required placeholder="0.00" />
              </div>
            </div>
            <div>
              <label className="text-xs text-gray-400 mb-1 block">Description</label>
              <input className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-white text-sm focus:outline-none focus:border-indigo-500"
                value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} required placeholder="e.g. Grocery run" />
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="text-xs text-gray-400 mb-1 block">Account</label>
                <select className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-white text-sm focus:outline-none focus:border-indigo-500"
                  value={form.account_id} onChange={(e) => setForm({ ...form, account_id: e.target.value })} required>
                  <option value="">Select account</option>
                  {accounts.map((a) => <option key={a.id} value={a.id}>{a.name}</option>)}
                </select>
              </div>
              <div>
                <label className="text-xs text-gray-400 mb-1 block">Category</label>
                <select className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-white text-sm focus:outline-none focus:border-indigo-500"
                  value={form.category_id} onChange={(e) => setForm({ ...form, category_id: e.target.value })}>
                  <option value="">Uncategorised</option>
                  {categories.map((c) => <option key={c.id} value={c.id}>{c.icon} {c.name}</option>)}
                </select>
              </div>
            </div>
            <div>
              <label className="text-xs text-gray-400 mb-1 block">Date</label>
              <input type="date" className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-white text-sm focus:outline-none focus:border-indigo-500"
                value={form.date} onChange={(e) => setForm({ ...form, date: e.target.value })} required />
            </div>
            <div>
              <label className="text-xs text-gray-400 mb-1 block">Budget (optional — auto-set from account)</label>
              <select className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-white text-sm focus:outline-none focus:border-indigo-500"
                value={form.budget_id} onChange={(e) => setForm({ ...form, budget_id: e.target.value })}>
                <option value="">Auto (from account)</option>
                {budgets.map((b) => <option key={b.id} value={b.id}>{b.icon} {b.name}</option>)}
              </select>
            </div>
            <div>
              <label className="text-xs text-gray-400 mb-1 block">Notes (optional)</label>
              <input className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-white text-sm focus:outline-none focus:border-indigo-500"
                value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} placeholder="Any additional notes" />
            </div>
            <div className="flex gap-3 pt-2">
              <button type="button" onClick={() => setShowModal(false)} className="flex-1 bg-gray-800 hover:bg-gray-700 text-white px-4 py-2 rounded-lg text-sm">Cancel</button>
              <button type="submit" className="flex-1 bg-indigo-600 hover:bg-indigo-700 text-white px-4 py-2 rounded-lg text-sm font-medium">
                {editing ? 'Save Changes' : 'Add Transaction'}
              </button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  );
}
