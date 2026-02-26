import { useEffect, useState } from 'react';
import { api } from '../api';

const ACCOUNT_TYPES = ['checking', 'savings', 'credit_card', 'investment', 'cash'];
const ICONS = { checking: '🏦', savings: '💰', credit_card: '💳', investment: '📈', cash: '💵' };
const fmt = (n) => new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' }).format(n);


function Modal({ title, onClose, children }) {
  return (
    <div className="fixed inset-0 bg-black/70 flex items-center justify-center z-50">
      <div className="bg-gray-900 border border-gray-700 rounded-xl w-full max-w-md p-6">
        <div className="flex justify-between items-center mb-4">
          <h3 className="text-lg font-semibold text-white">{title}</h3>
          <button onClick={onClose} className="text-gray-400 hover:text-white text-xl">×</button>
        </div>
        {children}
      </div>
    </div>
  );
}

export default function Accounts() {
  const [accounts, setAccounts] = useState([]);
  const [budgets, setBudgets] = useState([]);
  const [showModal, setShowModal] = useState(false);
  const [editing, setEditing] = useState(null);
  const [form, setForm] = useState({ name: '', type: 'checking', institution: '', balance: '', currency: 'USD', budget_id: '' });
  const [error, setError] = useState('');

  const load = () => api.getAccounts().then(setAccounts);
  useEffect(() => {
    load();
    api.getBudgets().then(setBudgets);
  }, []);

  const openCreate = () => {
    setEditing(null);
    setForm({ name: '', type: 'checking', institution: '', balance: '', currency: 'USD', budget_id: '' });
    setError('');
    setShowModal(true);
  };

  const openEdit = (acc) => {
    setEditing(acc);
    setForm({ name: acc.name, type: acc.type, institution: acc.institution || '', balance: acc.balance, currency: acc.currency, budget_id: acc.budget_id || '' });
    setError('');
    setShowModal(true);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    try {
      const payload = { ...form, balance: parseFloat(form.balance) || 0, budget_id: form.budget_id ? parseInt(form.budget_id) : null };
      if (editing) {
        await api.updateAccount(editing.id, payload);
      } else {
        await api.createAccount(payload);
      }
      setShowModal(false);
      load();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleDelete = async (id) => {
    if (!confirm('Delete this account and all its transactions?')) return;
    await api.deleteAccount(id);
    load();
  };

  const totalBalance = accounts.reduce((s, a) => s + a.balance, 0);

  return (
    <div className="p-8 space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <h2 className="text-2xl font-bold text-white">Accounts</h2>
          <p className="text-gray-500 text-sm mt-1">Total balance: <span className="text-indigo-400 font-semibold">{fmt(totalBalance)}</span></p>
        </div>
        <button onClick={openCreate} className="bg-indigo-600 hover:bg-indigo-700 text-white px-4 py-2 rounded-lg text-sm font-medium">
          + Add Account
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {accounts.map((acc) => (
          <div key={acc.id} className="bg-gray-900 border border-gray-800 rounded-xl p-5">
            <div className="flex justify-between items-start mb-3">
              <div className="flex items-center gap-2">
                <span className="text-2xl">{ICONS[acc.type] || '🏦'}</span>
                <div>
                  <p className="font-semibold text-white">{acc.name}</p>
                  <p className="text-xs text-gray-500 capitalize">{acc.type.replace('_', ' ')}</p>
                </div>
              </div>
              <div className="flex gap-2">
                <button onClick={() => openEdit(acc)} className="text-gray-400 hover:text-white text-sm">✏️</button>
                <button onClick={() => handleDelete(acc.id)} className="text-gray-400 hover:text-red-400 text-sm">🗑️</button>
              </div>
            </div>
            {acc.institution && <p className="text-xs text-gray-500 mb-1">{acc.institution}</p>}
            {acc.budget && (
              <span className="inline-block text-xs px-2 py-0.5 rounded-full mb-2" style={{ background: acc.budget.color + '22', color: acc.budget.color }}>
                {acc.budget.icon} {acc.budget.name}
              </span>
            )}
            <p className={`text-xl font-bold ${acc.balance >= 0 ? 'text-white' : 'text-red-400'}`}>{fmt(acc.balance)}</p>
          </div>
        ))}
        {accounts.length === 0 && (
          <div className="col-span-3 text-center py-12 text-gray-600">No accounts yet. Add one to get started.</div>
        )}
      </div>

      {showModal && (
        <Modal title={editing ? 'Edit Account' : 'Add Account'} onClose={() => setShowModal(false)}>
          <form onSubmit={handleSubmit} className="space-y-4">
            {error && <p className="text-red-400 text-sm">{error}</p>}
            <div>
              <label className="text-xs text-gray-400 mb-1 block">Account Name</label>
              <input className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-white text-sm focus:outline-none focus:border-indigo-500"
                value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required placeholder="e.g. Chase Checking" />
            </div>
            <div>
              <label className="text-xs text-gray-400 mb-1 block">Type</label>
              <select className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-white text-sm focus:outline-none focus:border-indigo-500"
                value={form.type} onChange={(e) => setForm({ ...form, type: e.target.value })}>
                {ACCOUNT_TYPES.map((t) => <option key={t} value={t}>{t.replace('_', ' ')}</option>)}
              </select>
            </div>
            <div>
              <label className="text-xs text-gray-400 mb-1 block">Institution (optional)</label>
              <input className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-white text-sm focus:outline-none focus:border-indigo-500"
                value={form.institution} onChange={(e) => setForm({ ...form, institution: e.target.value })} placeholder="e.g. Chase Bank" />
            </div>
            <div>
              <label className="text-xs text-gray-400 mb-1 block">Budget</label>
              <select className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-white text-sm focus:outline-none focus:border-indigo-500"
                value={form.budget_id} onChange={(e) => setForm({ ...form, budget_id: e.target.value })}>
                <option value="">No Budget</option>
                {budgets.map((b) => <option key={b.id} value={b.id}>{b.icon} {b.name}</option>)}
              </select>
            </div>
            <div>
              <label className="text-xs text-gray-400 mb-1 block">Current Balance</label>
              <input type="number" step="0.01" className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-white text-sm focus:outline-none focus:border-indigo-500"
                value={form.balance} onChange={(e) => setForm({ ...form, balance: e.target.value })} placeholder="0.00" />
            </div>
            <div className="flex gap-3 pt-2">
              <button type="button" onClick={() => setShowModal(false)} className="flex-1 bg-gray-800 hover:bg-gray-700 text-white px-4 py-2 rounded-lg text-sm">Cancel</button>
              <button type="submit" className="flex-1 bg-indigo-600 hover:bg-indigo-700 text-white px-4 py-2 rounded-lg text-sm font-medium">
                {editing ? 'Save Changes' : 'Add Account'}
              </button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  );
}
