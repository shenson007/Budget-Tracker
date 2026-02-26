import { useEffect, useState } from 'react';
import { api } from '../api';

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

export default function Categories() {
  const [categories, setCategories] = useState([]);
  const [showModal, setShowModal] = useState(false);
  const [editing, setEditing] = useState(null);
  const [form, setForm] = useState({ name: '', color: '#6366f1', icon: '💳' });
  const [error, setError] = useState('');

  const load = () => api.getCategories().then(setCategories);
  useEffect(() => { load(); }, []);

  const handleSeed = async () => {
    await api.seedCategories();
    load();
  };

  const openCreate = () => {
    setEditing(null);
    setForm({ name: '', color: '#6366f1', icon: '💳' });
    setError('');
    setShowModal(true);
  };

  const openEdit = (cat) => {
    setEditing(cat);
    setForm({ name: cat.name, color: cat.color, icon: cat.icon });
    setError('');
    setShowModal(true);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    try {
      if (editing) {
        await api.updateCategory(editing.id, form);
      } else {
        await api.createCategory(form);
      }
      setShowModal(false);
      load();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleDelete = async (id) => {
    if (!confirm('Delete this category?')) return;
    await api.deleteCategory(id);
    load();
  };

  return (
    <div className="p-8 space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <h2 className="text-2xl font-bold text-white">Categories</h2>
          <p className="text-gray-500 text-sm mt-1">Organise your spending</p>
        </div>
        <div className="flex gap-2">
          {categories.length === 0 && (
            <button onClick={handleSeed} className="bg-gray-700 hover:bg-gray-600 text-white px-4 py-2 rounded-lg text-sm">
              Load Defaults
            </button>
          )}
          <button onClick={openCreate} className="bg-indigo-600 hover:bg-indigo-700 text-white px-4 py-2 rounded-lg text-sm font-medium">
            + Add Category
          </button>
        </div>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-3">
        {categories.map((cat) => (
          <div key={cat.id} className="bg-gray-900 border border-gray-800 rounded-xl p-4 flex items-center justify-between">
            <div className="flex items-center gap-3">
              <span className="text-2xl">{cat.icon}</span>
              <div>
                <p className="text-sm font-medium text-white">{cat.name}</p>
                <div className="flex items-center gap-1 mt-1">
                  <div className="w-3 h-3 rounded-full" style={{ background: cat.color }} />
                  <span className="text-xs text-gray-500">{cat.color}</span>
                </div>
              </div>
            </div>
            <div className="flex flex-col gap-1">
              <button onClick={() => openEdit(cat)} className="text-gray-500 hover:text-white text-xs">✏️</button>
              <button onClick={() => handleDelete(cat.id)} className="text-gray-500 hover:text-red-400 text-xs">🗑️</button>
            </div>
          </div>
        ))}
        {categories.length === 0 && (
          <div className="col-span-4 text-center py-12 text-gray-600">
            No categories yet. Load defaults or add your own.
          </div>
        )}
      </div>

      {showModal && (
        <Modal title={editing ? 'Edit Category' : 'Add Category'} onClose={() => setShowModal(false)}>
          <form onSubmit={handleSubmit} className="space-y-4">
            {error && <p className="text-red-400 text-sm">{error}</p>}
            <div>
              <label className="text-xs text-gray-400 mb-1 block">Name</label>
              <input className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-white text-sm focus:outline-none focus:border-indigo-500"
                value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required placeholder="e.g. Groceries" />
            </div>
            <div>
              <label className="text-xs text-gray-400 mb-1 block">Icon (emoji)</label>
              <input className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-white text-sm focus:outline-none focus:border-indigo-500"
                value={form.icon} onChange={(e) => setForm({ ...form, icon: e.target.value })} placeholder="🛒" />
            </div>
            <div>
              <label className="text-xs text-gray-400 mb-1 block">Color</label>
              <div className="flex gap-2 items-center">
                <input type="color" className="bg-gray-800 border border-gray-700 rounded h-9 w-16 cursor-pointer"
                  value={form.color} onChange={(e) => setForm({ ...form, color: e.target.value })} />
                <input className="flex-1 bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-white text-sm focus:outline-none focus:border-indigo-500"
                  value={form.color} onChange={(e) => setForm({ ...form, color: e.target.value })} placeholder="#6366f1" />
              </div>
            </div>
            <div className="flex gap-3 pt-2">
              <button type="button" onClick={() => setShowModal(false)} className="flex-1 bg-gray-800 hover:bg-gray-700 text-white px-4 py-2 rounded-lg text-sm">Cancel</button>
              <button type="submit" className="flex-1 bg-indigo-600 hover:bg-indigo-700 text-white px-4 py-2 rounded-lg text-sm font-medium">
                {editing ? 'Save' : 'Add Category'}
              </button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  );
}
