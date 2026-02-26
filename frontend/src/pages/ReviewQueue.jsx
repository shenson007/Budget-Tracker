import { useEffect, useState } from 'react';
import { api } from '../api';

const fmt = (n) => new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' }).format(n);

export default function ReviewQueue() {
  const [queue, setQueue]         = useState([]);
  const [budgets, setBudgets]     = useState([]);
  const [categories, setCategories] = useState([]);
  const [loading, setLoading]     = useState(true);
  const [saving, setSaving]       = useState(null);
  const [edits, setEdits]         = useState({});
  const [changingBudget, setChangingBudget] = useState(null); // id of row where user is changing budget

  const load = async () => {
    setLoading(true);
    const [q, b, c] = await Promise.all([api.getQueue(), api.getBudgets(), api.getCategories()]);
    setQueue(q);
    setBudgets(b);
    setCategories(c);
    const e = {};
    q.forEach(tx => { e[tx.id] = { description: tx.description, category_id: tx.category_id || '' }; });
    setEdits(e);
    setLoading(false);
  };

  useEffect(() => { load(); }, []);

  const setEdit = (id, field, val) =>
    setEdits(prev => ({ ...prev, [id]: { ...prev[id], [field]: val } }));

  const approve = async (tx, budgetId) => {
    setSaving(tx.id);
    const e = edits[tx.id] || {};
    await api.reviewTransaction(tx.id, {
      budget_id:   budgetId || tx.budget_id,
      description: e.description ?? tx.description,
      category_id: e.category_id ? parseInt(e.category_id) : tx.category_id,
      reviewed:    true,
    });
    setQueue(prev => prev.filter(t => t.id !== tx.id));
    setChangingBudget(null);
    setSaving(null);
  };

  if (loading) return <div className="p-8 text-gray-400">Loading…</div>;

  return (
    <div className="p-8 space-y-4">
      <div>
        <h2 className="text-2xl font-bold text-white">Review Queue</h2>
        <p className="text-gray-500 text-sm mt-1">
          {queue.length === 0 ? 'All caught up.' : `${queue.length} transaction${queue.length !== 1 ? 's' : ''} pending — click ✓ to approve or change budget`}
        </p>
      </div>

      {queue.length === 0 ? (
        <div className="text-center py-20">
          <div className="text-5xl mb-4">✅</div>
          <p className="text-lg text-white font-medium">Nothing to review</p>
          <p className="text-gray-500 text-sm mt-1">Import some transactions and they'll appear here.</p>
        </div>
      ) : (
        <div className="bg-gray-900 border border-gray-800 rounded-xl overflow-hidden">
          <table className="w-full">
            <thead>
              <tr className="border-b border-gray-800 text-gray-500 text-xs uppercase tracking-wider">
                <th className="text-left px-4 py-3">Description</th>
                <th className="text-left px-4 py-3">Card</th>
                <th className="text-right px-4 py-3">Amount</th>
                <th className="text-left px-4 py-3">Category</th>
                <th className="text-center px-4 py-3">Budget</th>
                <th className="text-center px-4 py-3">Action</th>
              </tr>
            </thead>
            <tbody>
              {queue.map(tx => {
                const e = edits[tx.id] || {};
                const isSaving = saving === tx.id;
                const isChanging = changingBudget === tx.id;

                return (
                  <tr key={tx.id} className={`border-b border-gray-800 transition-opacity ${isSaving ? 'opacity-40 pointer-events-none' : 'hover:bg-gray-800/40'}`}>
                    {/* Description - editable inline */}
                    <td className="px-4 py-3">
                      <input
                        className="bg-transparent text-white text-sm font-medium w-full focus:bg-gray-800 focus:outline-none focus:border-b-2 focus:border-indigo-500 py-1"
                        value={e.description ?? tx.description}
                        onChange={ev => setEdit(tx.id, 'description', ev.target.value)}
                      />
                    </td>
                    
                    {/* Card */}
                    <td className="px-4 py-3 text-sm text-gray-400 whitespace-nowrap">{tx.account?.name ?? '—'}</td>
                    
                    {/* Amount */}
                    <td className={`px-4 py-3 text-right text-sm font-semibold whitespace-nowrap ${tx.type === 'debit' ? 'text-red-400' : 'text-green-400'}`}>
                      {tx.type === 'debit' ? '-' : '+'}{fmt(tx.amount)}
                    </td>
                    
                    {/* Category */}
                    <td className="px-4 py-3">
                      <select
                        className="bg-gray-800 border border-gray-700 rounded px-2 py-1 text-white text-xs focus:outline-none focus:border-indigo-500"
                        value={e.category_id ?? tx.category_id ?? ''}
                        onChange={ev => setEdit(tx.id, 'category_id', ev.target.value)}
                      >
                        <option value="">Uncategorised</option>
                        {categories.map(c => (
                          <option key={c.id} value={c.id}>{c.icon} {c.name}</option>
                        ))}
                      </select>
                    </td>
                    
                    {/* Budget - shows guess, clickable to change */}
                    <td className="px-4 py-3 text-center">
                      {isChanging ? (
                        <div className="flex gap-1 flex-wrap justify-center">
                          {budgets.map(b => (
                            <button
                              key={b.id}
                              onClick={() => approve(tx, b.id)}
                              className={`px-2 py-1 rounded text-xs font-medium border transition-all ${
                                tx.budget?.id === b.id
                                  ? 'border-2'
                                  : 'border-gray-700 text-gray-400 hover:text-white'
                              }`}
                              style={tx.budget?.id === b.id ? { borderColor: b.color, background: b.color + '22', color: b.color } : {}}
                            >
                              {b.icon} {b.name}
                            </button>
                          ))}
                        </div>
                      ) : (
                        <button
                          onClick={() => setChangingBudget(tx.id)}
                          className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg text-sm font-medium border"
                          style={{ borderColor: tx.budget?.color, background: tx.budget?.color + '22', color: tx.budget?.color }}
                        >
                          {tx.budget?.icon} {tx.budget?.name}
                        </button>
                      )}
                    </td>
                    
                    {/* Action - Approve button */}
                    <td className="px-4 py-3 text-center">
                      {!isChanging && (
                        <button
                          onClick={() => approve(tx, tx.budget_id)}
                          className="text-green-400 hover:text-green-300 text-lg font-bold"
                          title="Approve and mark as reviewed"
                        >
                          ✓
                        </button>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
