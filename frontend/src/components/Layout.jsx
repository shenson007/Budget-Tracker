import { Outlet, NavLink } from 'react-router-dom';
import { useEffect, useState } from 'react';
import { api } from '../api';

const baseNav = [
  { to: '/dashboard',    label: 'Dashboard',     icon: '📊' },
  { to: '/budgets',      label: 'Budgets',        icon: '💼' },
  { to: '/transactions', label: 'Transactions',   icon: '💳' },
  { to: '/review',       label: 'Review Queue',   icon: '🔔', badge: true },
  { to: '/import',       label: 'Import',         icon: '📥' },
  { to: '/accounts',     label: 'Accounts',       icon: '🏦' },
  { to: '/categories',   label: 'Categories',     icon: '🏷️' },
];

export default function Layout() {
  const [queueCount, setQueueCount] = useState(0);

  useEffect(() => {
    const refresh = () => api.getQueueCount().then(d => setQueueCount(d.count)).catch(() => {});
    refresh();
    const id = setInterval(refresh, 30000);
    return () => clearInterval(id);
  }, []);

  return (
    <div className="flex h-screen overflow-hidden">
      <aside className="w-64 bg-gray-900 border-r border-gray-800 flex flex-col">
        <div className="p-6 border-b border-gray-800">
          <h1 className="text-xl font-bold text-white">⚡ GridCrash</h1>
          <p className="text-xs text-gray-500 mt-1">Budget Manager</p>
        </div>
        <nav className="flex-1 p-4 space-y-1">
          {baseNav.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                  isActive
                    ? 'bg-indigo-600 text-white'
                    : 'text-gray-400 hover:text-white hover:bg-gray-800'
                }`
              }
            >
              <span>{item.icon}</span>
              <span className="flex-1">{item.label}</span>
              {item.badge && queueCount > 0 && (
                <span className="bg-red-500 text-white text-xs font-bold px-1.5 py-0.5 rounded-full min-w-[20px] text-center">
                  {queueCount}
                </span>
              )}
            </NavLink>
          ))}
        </nav>
        <div className="p-4 border-t border-gray-800">
          <p className="text-xs text-gray-600 text-center">gridcrash.io</p>
        </div>
      </aside>

      <main className="flex-1 overflow-y-auto bg-gray-950">
        <Outlet />
      </main>
    </div>
  );
}
