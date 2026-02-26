import { useEffect, useRef, useState } from 'react';
import { api } from '../api';

const fmt = (n) => new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' }).format(n);

const ACCEPT = '.csv,.pdf,.png,.jpg,.jpeg,.webp';

// ── Upload Step ───────────────────────────────────────────────────────────────
function UploadStep({ onParsed, onError }) {
  const [dragging, setDragging] = useState(false);
  const [loading, setLoading] = useState(false);
  const [status, setStatus] = useState('');
  const inputRef = useRef();

  const handleFile = async (file) => {
    if (!file) return;
    setLoading(true);
    setStatus(`Parsing ${file.name}…`);
    const form = new FormData();
    form.append('file', file);
    try {
      const res = await fetch('http://localhost:8000/api/import/preview', {
        method: 'POST',
        body: form,
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || `HTTP ${res.status}`);
      }
      const data = await res.json();
      onParsed(data);
    } catch (e) {
      onError(e.message);
    } finally {
      setLoading(false);
      setStatus('');
    }
  };

  const onDrop = (e) => {
    e.preventDefault();
    setDragging(false);
    handleFile(e.dataTransfer.files[0]);
  };

  return (
    <div className="max-w-2xl mx-auto">
      <div
        className={`border-2 border-dashed rounded-xl p-16 text-center cursor-pointer transition-colors ${
          dragging ? 'border-indigo-500 bg-indigo-500/10' : 'border-gray-700 hover:border-gray-500'
        } ${loading ? 'opacity-50 pointer-events-none' : ''}`}
        onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
        onDragLeave={() => setDragging(false)}
        onDrop={onDrop}
        onClick={() => inputRef.current?.click()}
      >
        <input ref={inputRef} type="file" accept={ACCEPT} className="hidden"
          onChange={(e) => handleFile(e.target.files[0])} />

        {loading ? (
          <div>
            <div className="text-4xl mb-4 animate-pulse">🤖</div>
            <p className="text-white font-medium">{status}</p>
            <p className="text-gray-500 text-sm mt-2">Claude is reading your statement…</p>
          </div>
        ) : (
          <div>
            <div className="text-5xl mb-4">📄</div>
            <p className="text-white font-medium text-lg">Drop your statement here</p>
            <p className="text-gray-500 text-sm mt-2">or click to browse</p>
            <div className="flex justify-center gap-2 mt-4">
              {['CSV', 'PDF', 'PNG', 'JPG'].map((t) => (
                <span key={t} className="bg-gray-800 text-gray-400 text-xs px-2 py-1 rounded">{t}</span>
              ))}
            </div>
            <p className="text-gray-600 text-xs mt-4">
              Bank statements, credit card statements, or screenshots of spending
            </p>
          </div>
        )}
      </div>
    </div>
  );
}

// ── Review Step ───────────────────────────────────────────────────────────────
function ReviewStep({ preview, accounts, budgets, categories, onConfirm, onBack }) {
  const [rows, setRows] = useState(() =>
    preview.transactions.map((tx, i) => ({
      ...tx,
      id: i,
      account_id: accounts[0]?.id || '',
      budget_id: accounts[0]?.budget_id || '',
      category_id: '',
      skip: false,
    }))
  );
  const [bulkAccount, setBulkAccount] = useState('');
  const [bulkBudget, setBulkBudget] = useState('');
  const [bulkCategory, setBulkCategory] = useState('');
  const [importing, setImporting] = useState(false);

  const setRow = (id, field, value) =>
    setRows((prev) => prev.map((r) => (r.id === id ? { ...r, [field]: value } : r)));

  const applyBulk = () => {
    setRows((prev) => prev.map((r) => ({
      ...r,
      ...(bulkAccount   ? { account_id:  parseInt(bulkAccount)  } : {}),
      ...(bulkBudget    ? { budget_id:   parseInt(bulkBudget)   } : {}),
      ...(bulkCategory  ? { category_id: parseInt(bulkCategory) } : {}),
    })));
  };

  // Auto-set budget when account changes for a row
  const handleAccountChange = (id, accountId) => {
    const acc = accounts.find((a) => a.id === parseInt(accountId));
    setRows((prev) => prev.map((r) => r.id === id
      ? { ...r, account_id: parseInt(accountId), budget_id: acc?.budget_id || r.budget_id }
      : r
    ));
  };

  const handleSubmit = async () => {
    const active = rows.filter((r) => !r.skip && r.account_id);
    if (!active.length) return;
    setImporting(true);
    try {
      await onConfirm(active.map((r) => ({
        date: r.date,
        description: r.description,
        amount: r.amount,
        type: r.type,
        account_id: parseInt(r.account_id),
        budget_id: r.budget_id ? parseInt(r.budget_id) : null,
        category_id: r.category_id ? parseInt(r.category_id) : null,
      })));
    } finally {
      setImporting(false);
    }
  };

  const activeCount = rows.filter((r) => !r.skip).length;

  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-lg font-semibold text-white">
            Review {preview.transactions.length} transactions
            {preview.institution && <span className="text-gray-400 font-normal text-sm ml-2">· {preview.institution}</span>}
          </h3>
          {preview.parse_notes && <p className="text-xs text-gray-500 mt-0.5">{preview.parse_notes}</p>}
        </div>
        <button onClick={onBack} className="text-gray-400 hover:text-white text-sm">← Upload another</button>
      </div>

      {/* Bulk apply bar */}
      <div className="bg-gray-900 border border-gray-800 rounded-xl p-4">
        <p className="text-xs text-gray-500 uppercase tracking-wider mb-3">Apply to all rows</p>
        <div className="flex gap-3 flex-wrap items-end">
          <div>
            <label className="text-xs text-gray-500 block mb-1">Account</label>
            <select className="bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-white text-sm focus:outline-none"
              value={bulkAccount} onChange={(e) => setBulkAccount(e.target.value)}>
              <option value="">—</option>
              {accounts.map((a) => <option key={a.id} value={a.id}>{a.name}</option>)}
            </select>
          </div>
          <div>
            <label className="text-xs text-gray-500 block mb-1">Budget</label>
            <select className="bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-white text-sm focus:outline-none"
              value={bulkBudget} onChange={(e) => setBulkBudget(e.target.value)}>
              <option value="">—</option>
              {budgets.map((b) => <option key={b.id} value={b.id}>{b.icon} {b.name}</option>)}
            </select>
          </div>
          <div>
            <label className="text-xs text-gray-500 block mb-1">Category</label>
            <select className="bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-white text-sm focus:outline-none"
              value={bulkCategory} onChange={(e) => setBulkCategory(e.target.value)}>
              <option value="">—</option>
              {categories.map((c) => <option key={c.id} value={c.id}>{c.icon} {c.name}</option>)}
            </select>
          </div>
          <button onClick={applyBulk} className="bg-gray-700 hover:bg-gray-600 text-white px-4 py-2 rounded-lg text-sm">
            Apply to all
          </button>
        </div>
      </div>

      {/* Transaction rows */}
      <div className="bg-gray-900 border border-gray-800 rounded-xl overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-gray-800 text-gray-500 text-xs uppercase tracking-wider">
                <th className="px-4 py-3 w-8">
                  <input type="checkbox" checked={rows.every((r) => !r.skip)}
                    onChange={(e) => setRows((prev) => prev.map((r) => ({ ...r, skip: !e.target.checked })))}
                    className="rounded" />
                </th>
                <th className="text-left px-4 py-3">Date</th>
                <th className="text-left px-4 py-3">Description</th>
                <th className="text-right px-4 py-3">Amount</th>
                <th className="text-left px-4 py-3">Account</th>
                <th className="text-left px-4 py-3">Budget</th>
                <th className="text-left px-4 py-3">Category</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.id}
                  className={`border-b border-gray-800 last:border-0 transition-colors ${row.skip ? 'opacity-30' : 'hover:bg-gray-800/40'}`}>
                  <td className="px-4 py-2.5 text-center">
                    <input type="checkbox" checked={!row.skip}
                      onChange={(e) => setRow(row.id, 'skip', !e.target.checked)}
                      className="rounded" />
                  </td>
                  <td className="px-4 py-2.5 text-gray-400 whitespace-nowrap">{row.date}</td>
                  <td className="px-4 py-2.5">
                    <input
                      className="bg-transparent text-gray-200 text-sm w-full focus:outline-none focus:bg-gray-800 rounded px-1 -mx-1"
                      value={row.description}
                      onChange={(e) => setRow(row.id, 'description', e.target.value)}
                    />
                  </td>
                  <td className={`px-4 py-2.5 text-right font-medium whitespace-nowrap ${row.type === 'debit' ? 'text-red-400' : 'text-green-400'}`}>
                    {row.type === 'debit' ? '-' : '+'}{fmt(row.amount)}
                  </td>
                  <td className="px-4 py-2.5">
                    <select className="bg-gray-800 border border-gray-700 rounded px-2 py-1 text-white text-xs focus:outline-none w-44"
                      value={row.account_id}
                      onChange={(e) => handleAccountChange(row.id, e.target.value)}>
                      <option value="">Select…</option>
                      {accounts.map((a) => <option key={a.id} value={a.id}>{a.name}</option>)}
                    </select>
                  </td>
                  <td className="px-4 py-2.5">
                    <select className="bg-gray-800 border border-gray-700 rounded px-2 py-1 text-white text-xs focus:outline-none w-36"
                      value={row.budget_id || ''}
                      onChange={(e) => setRow(row.id, 'budget_id', e.target.value)}>
                      <option value="">—</option>
                      {budgets.map((b) => <option key={b.id} value={b.id}>{b.icon} {b.name}</option>)}
                    </select>
                  </td>
                  <td className="px-4 py-2.5">
                    <select className="bg-gray-800 border border-gray-700 rounded px-2 py-1 text-white text-xs focus:outline-none w-40"
                      value={row.category_id || ''}
                      onChange={(e) => setRow(row.id, 'category_id', e.target.value)}>
                      <option value="">Uncategorised</option>
                      {categories.map((c) => <option key={c.id} value={c.id}>{c.icon} {c.name}</option>)}
                    </select>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Footer */}
      <div className="flex justify-between items-center">
        <p className="text-sm text-gray-500">{activeCount} of {rows.length} transactions selected</p>
        <button
          onClick={handleSubmit}
          disabled={importing || activeCount === 0}
          className="bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white px-6 py-2.5 rounded-lg text-sm font-medium"
        >
          {importing ? 'Importing…' : `Import ${activeCount} transactions`}
        </button>
      </div>
    </div>
  );
}

// ── Success Step ──────────────────────────────────────────────────────────────
function SuccessStep({ count, onAnother }) {
  return (
    <div className="max-w-md mx-auto text-center py-16">
      <div className="text-6xl mb-4">✅</div>
      <h3 className="text-2xl font-bold text-white mb-2">{count} transactions imported</h3>
      <p className="text-gray-500 mb-8">Your accounts and budgets have been updated.</p>
      <div className="flex gap-3 justify-center">
        <button onClick={onAnother} className="bg-indigo-600 hover:bg-indigo-700 text-white px-5 py-2 rounded-lg text-sm font-medium">
          Import another
        </button>
        <a href="/transactions" className="bg-gray-800 hover:bg-gray-700 text-white px-5 py-2 rounded-lg text-sm font-medium inline-block">
          View transactions
        </a>
      </div>
    </div>
  );
}

// ── Main Page ─────────────────────────────────────────────────────────────────
export default function Import() {
  const [step, setStep] = useState('upload');   // upload | review | success
  const [preview, setPreview] = useState(null);
  const [accounts, setAccounts] = useState([]);
  const [budgets, setBudgets] = useState([]);
  const [categories, setCategories] = useState([]);
  const [error, setError] = useState('');
  const [importedCount, setImportedCount] = useState(0);
  const [scanState, setScanState] = useState(null);
  const [scanning, setScanning] = useState(false);

  useEffect(() => {
    api.getAccounts().then(setAccounts);
    api.getBudgets().then(setBudgets);
    api.getCategories().then(setCategories);
    fetch('http://localhost:8000/api/photos/state').then(r => r.json()).then(setScanState);
  }, []);

  const handlePhotoScan = async () => {
    setScanning(true);
    setError('');
    try {
      const res = await fetch('http://localhost:8000/api/photos/scan', { method: 'POST' });
      const data = await res.json();
      // Refresh scan state
      const state = await fetch('http://localhost:8000/api/photos/state').then(r => r.json());
      setScanState(state);
      if (data.hits?.length > 0) {
        // Convert photo scan hits into preview format
        const allTx = data.hits.flatMap(hit =>
          hit.transactions.map(tx => ({
            date: tx.date === 'pending' ? new Date().toISOString().split('T')[0] : tx.date,
            description: tx.description,
            amount: tx.amount,
            type: tx.type,
          }))
        );
        setPreview({
          transactions: allTx,
          source_type: 'image',
          institution: data.hits.map(h => h.institution).filter(Boolean).join(', '),
          parse_notes: `Found in ${data.hits.length} photo(s) from your library`,
        });
        setStep('review');
      } else {
        setError(`Scanned ${data.scanned} photos — no new financial screenshots found.`);
      }
    } catch (e) {
      setError(e.message);
    } finally {
      setScanning(false);
    }
  };

  const handleParsed = (data) => {
    if (!data.transactions?.length) {
      setError('No transactions found in the file. Try a different format.');
      return;
    }
    setPreview(data);
    setStep('review');
    setError('');
  };

  const handleConfirm = async (transactions) => {
    const res = await fetch('http://localhost:8000/api/import/confirm', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ transactions }),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || 'Import failed');
    }
    const data = await res.json();
    setImportedCount(data.imported);
    setStep('success');
  };

  return (
    <div className="p-8 space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-white">Import Transactions</h2>
        <p className="text-gray-500 text-sm mt-1">
          Upload a bank statement, credit card statement, or screenshot — Claude will extract the transactions.
        </p>
      </div>

      {error && (
        <div className="bg-red-500/10 border border-red-500/30 rounded-xl p-4 text-red-400 text-sm">
          {error}
          <button onClick={() => setError('')} className="ml-3 underline">dismiss</button>
        </div>
      )}

      {step === 'upload' && (
        <div className="space-y-6">
          {/* Scan Photos button */}
          <div className="bg-gray-900 border border-gray-800 rounded-xl p-5 flex items-center justify-between">
            <div>
              <p className="text-white font-medium">📱 Scan Apple Photos</p>
              <p className="text-gray-500 text-sm mt-0.5">
                Find new financial screenshots in your library automatically.
                {scanState && (
                  <span className="ml-2 text-gray-600">
                    {scanState.total_reviewed} reviewed · {scanState.financial_found} financial found to date
                    {scanState.last_scan && ` · last scan ${new Date(scanState.last_scan).toLocaleString()}`}
                  </span>
                )}
              </p>
            </div>
            <button
              onClick={handlePhotoScan}
              disabled={scanning}
              className="bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white px-5 py-2.5 rounded-lg text-sm font-medium whitespace-nowrap ml-6"
            >
              {scanning ? '🔍 Scanning…' : '🔍 Scan Now'}
            </button>
          </div>

          <div className="flex items-center gap-4">
            <div className="flex-1 border-t border-gray-800" />
            <span className="text-gray-600 text-sm">or upload manually</span>
            <div className="flex-1 border-t border-gray-800" />
          </div>

          <UploadStep onParsed={handleParsed} onError={setError} />
        </div>
      )}
      {step === 'review' && preview && (
        <ReviewStep
          preview={preview}
          accounts={accounts}
          budgets={budgets}
          categories={categories}
          onConfirm={handleConfirm}
          onBack={() => setStep('upload')}
        />
      )}
      {step === 'success' && (
        <SuccessStep count={importedCount} onAnother={() => { setStep('upload'); setPreview(null); }} />
      )}
    </div>
  );
}
