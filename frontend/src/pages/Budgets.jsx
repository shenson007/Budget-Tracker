import { useEffect, useState } from 'react';
import { api } from '../api';

const fmt = (n) => new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' }).format(n ?? 0);

function barColor(percent) {
  if (percent == null) return '#6366f1';
  if (percent >= 100) return '#ef4444'; // red — over
  if (percent >= 75)  return '#f59e0b'; // yellow — approaching
  return '#22c55e';                      // green — good
}

function ProgressBar({ percent }) {
  const pct = Math.min(percent ?? 0, 100);
  return (
    <div className="w-full bg-gray-800 rounded-full h-2 mt-2">
      <div
        className="h-2 rounded-full transition-all duration-500"
        style={{ width: `${pct}%`, background: barColor(percent) }}
      />
    </div>
  );
}

function BudgetCard({ summary, onEdit }) {
  const { budget, spent_this_month, monthly_limit, remaining, percent_used, category_breakdown } = summary;
  const isOver = remaining !== null && remaining < 0;
  const isApproaching = !isOver && percent_used != null && percent_used >= 75;
  const statusColor = isOver ? 'text-red-400' : isApproaching ? 'text-yellow-400' : 'text-green-400';

  return (
    <div className="bg-gray-900 border border-gray-800 rounded-xl overflow-hidden">
      {/* Header */}
      <div className="p-5 border-b border-gray-800" style={{ borderLeftColor: budget.color, borderLeftWidth: 4 }}>
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <span className="text-2xl">{budget.icon}</span>
            <div>
              <h3 className="font-bold text-white text-lg">{budget.name}</h3>
              {budget.owner && <p className="text-xs text-gray-500">{budget.owner}</p>}
            </div>
          </div>
          <button onClick={() => onEdit(budget)} className="text-gray-500 hover:text-white text-sm">⚙️</button>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-2 gap-3 mt-4">
          <div>
            <p className="text-xs text-gray-500 uppercase tracking-wider">Spent</p>
            <p className="text-lg font-bold text-white">{fmt(spent_this_month)}</p>
          </div>
          <div>
            <p className="text-xs text-gray-500 uppercase tracking-wider">
              {monthly_limit ? 'Remaining' : 'No Limit'}
            </p>
            {monthly_limit ? (
              <p className={`text-lg font-bold ${statusColor}`}>{fmt(remaining)}</p>
            ) : (
              <p className="text-xs text-gray-600 mt-1">Set a limit →</p>
            )}
          </div>
        </div>

        {/* Progress bar */}
        {monthly_limit && (
          <div className="mt-3">
            <div className="flex justify-between text-xs text-gray-500 mb-1">
              <span>{fmt(spent_this_month)} of {fmt(monthly_limit)}</span>
              <span style={{ color: barColor(percent_used) }}>{percent_used?.toFixed(0)}%</span>
            </div>
            <ProgressBar percent={percent_used} />
          </div>
        )}
      </div>

      {/* Category Breakdown */}
      <div className="p-4">
        <p className="text-xs text-gray-500 uppercase tracking-wider mb-3">This Month by Category</p>
        {category_breakdown.length === 0 ? (
          <p className="text-xs text-gray-600 text-center py-4">No expenses logged yet</p>
        ) : (
          <div className="space-y-2">
            {category_breakdown.map((cat, i) => (
              <div key={i}>
                <div className="flex items-center justify-between text-sm">
                  <div className="flex items-center gap-2">
                    <span>{cat.category_icon}</span>
                    <span className="text-gray-300">{cat.category_name}</span>
                  </div>
                  <div className="flex items-center gap-3">
                    <span className="text-gray-400">{fmt(cat.spent)}</span>
                    {cat.limit && (
                      <span className={`text-xs ${cat.remaining < 0 ? 'text-red-400' : 'text-gray-500'}`}>
                        / {fmt(cat.limit)}
                      </span>
                    )}
                  </div>
                </div>
                {cat.limit && (
                  <ProgressBar percent={cat.percent_used} />
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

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

export default function Budgets() {
  const [summaries, setSummaries] = useState([]);
  const [budgets, setBudgets] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showModal, setShowModal] = useState(false);
  const [editing, setEditing] = useState(null);
  const [form, setForm] = useState({ name: '', owner: '', color: '#6366f1', icon: '💼', monthly_limit: '' });
  const [error, setError] = useState('');

  const load = async () => {
    setLoading(true);
    try {
      const bs = await api.getBudgets();
      setBudgets(bs);
      const summaryResults = await Promise.all(bs.map((b) => api.getBudgetSummary(b.id)));
      setSummaries(summaryResults);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  const handleSeed = async () => {
    await api.seedBudgets();
    load();
  };

  const openEdit = (budget) => {
    setEditing(budget);
    setForm({
      name: budget.name,
      owner: budget.owner || '',
      color: budget.color,
      icon: budget.icon,
      monthly_limit: budget.monthly_limit || '',
    });
    setError('');
    setShowModal(true);
  };

  const openCreate = () => {
    setEditing(null);
    setForm({ name: '', owner: '', color: '#6366f1', icon: '💼', monthly_limit: '' });
    setError('');
    setShowModal(true);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    try {
      const payload = {
        ...form,
        monthly_limit: form.monthly_limit ? parseFloat(form.monthly_limit) : null,
      };
      if (editing) {
        await api.updateBudget(editing.id, payload);
      } else {
        await api.createBudget(payload);
      }
      setShowModal(false);
      load();
    } catch (err) {
      setError(err.message);
    }
  };

  const totalSpent = summaries.reduce((s, b) => s + b.spent_this_month, 0);

  return (
    <div className="p-8 space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <h2 className="text-2xl font-bold text-white">Budgets</h2>
          <p className="text-gray-500 text-sm mt-1">
            {summaries.length} budgets · {fmt(totalSpent)} total spent this month
          </p>
        </div>
        <div className="flex gap-2">
          {budgets.length === 0 && (
            <button onClick={handleSeed} className="bg-gray-700 hover:bg-gray-600 text-white px-4 py-2 rounded-lg text-sm">
              Load Defaults
            </button>
          )}
          <button onClick={openCreate} className="bg-indigo-600 hover:bg-indigo-700 text-white px-4 py-2 rounded-lg text-sm font-medium">
            + Add Budget
          </button>
        </div>
      </div>

      {loading ? (
        <div className="text-gray-500 text-sm">Loading...</div>
      ) : summaries.length === 0 ? (
        <div className="text-center py-16 text-gray-600">
          <p className="text-4xl mb-4">💼</p>
          <p className="text-lg mb-2">No budgets yet</p>
          <p className="text-sm">Click "Load Defaults" to set up Shawn, Kimberly, and Household budgets.</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {summaries.map((s) => (
            <BudgetCard key={s.budget.id} summary={s} onEdit={openEdit} />
          ))}
        </div>
      )}

      {showModal && (
        <Modal title={editing ? 'Edit Budget' : 'Add Budget'} onClose={() => setShowModal(false)}>
          <form onSubmit={handleSubmit} className="space-y-4">
            {error && <p className="text-red-400 text-sm">{error}</p>}
            <div>
              <label className="text-xs text-gray-400 mb-1 block">Name</label>
              <input className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-white text-sm focus:outline-none focus:border-indigo-500"
                value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required placeholder="e.g. Household" />
            </div>
            <div>
              <label className="text-xs text-gray-400 mb-1 block">Owner (optional)</label>
              <input className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-white text-sm focus:outline-none focus:border-indigo-500"
                value={form.owner} onChange={(e) => setForm({ ...form, owner: e.target.value })} placeholder="e.g. Shawn" />
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="text-xs text-gray-400 mb-1 block">Icon (emoji)</label>
                <input className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-white text-sm focus:outline-none focus:border-indigo-500"
                  value={form.icon} onChange={(e) => setForm({ ...form, icon: e.target.value })} placeholder="💼" />
              </div>
              <div>
                <label className="text-xs text-gray-400 mb-1 block">Color</label>
                <div className="flex gap-2">
                  <input type="color" className="bg-gray-800 border border-gray-700 rounded h-9 w-12 cursor-pointer"
                    value={form.color} onChange={(e) => setForm({ ...form, color: e.target.value })} />
                  <input className="flex-1 bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-white text-sm focus:outline-none focus:border-indigo-500"
                    value={form.color} onChange={(e) => setForm({ ...form, color: e.target.value })} />
                </div>
              </div>
            </div>
            <div>
              <label className="text-xs text-gray-400 mb-1 block">Monthly Limit (optional)</label>
              <input type="number" step="0.01" min="0" className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-white text-sm focus:outline-none focus:border-indigo-500"
                value={form.monthly_limit} onChange={(e) => setForm({ ...form, monthly_limit: e.target.value })} placeholder="e.g. 3000.00" />
            </div>
            <div className="flex gap-3 pt-2">
              <button type="button" onClick={() => setShowModal(false)} className="flex-1 bg-gray-800 hover:bg-gray-700 text-white px-4 py-2 rounded-lg text-sm">Cancel</button>
              <button type="submit" className="flex-1 bg-indigo-600 hover:bg-indigo-700 text-white px-4 py-2 rounded-lg text-sm font-medium">
                {editing ? 'Save' : 'Add Budget'}
              </button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  );
}
