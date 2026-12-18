import type { ReactNode } from 'react';

interface AuthLayoutProps {
  title: string;
  subtitle: string;
  onBackHome: () => void;
  children: ReactNode;
}

export function AuthLayout({
  title,
  subtitle,
  onBackHome,
  children,
}: AuthLayoutProps) {
  return (
    <div className="min-h-screen bg-gradient-to-b from-brand-50 to-white flex flex-col">
      <header className="w-full max-w-5xl mx-auto px-6 py-5 flex items-center justify-between">
        <button
          type="button"
          onClick={onBackHome}
          className="text-xl font-bold tracking-tight text-slate-900 focus:outline-none focus:ring-2 focus:ring-brand-600 focus:ring-offset-2 rounded-md px-1"
        >
          Nutri<span className="text-brand-700">Wise</span>
        </button>
        <button
          type="button"
          onClick={onBackHome}
          className="text-sm font-medium text-slate-600 hover:text-brand-700 transition-colors focus:outline-none focus:ring-2 focus:ring-brand-600 focus:ring-offset-2 rounded-md px-2 py-1"
        >
          ← Back to Home
        </button>
      </header>

      <main className="flex-1 flex items-center justify-center px-4 sm:px-6 py-8">
        <div className="w-full max-w-4xl grid grid-cols-1 md:grid-cols-5 rounded-2xl border border-brand-100 bg-white shadow-sm overflow-hidden">
          <aside className="hidden md:flex md:col-span-2 bg-brand-700 text-white p-8 flex-col justify-between">
            <div>
              <span className="inline-flex items-center rounded-full bg-brand-800/70 px-3 py-1 text-xs font-semibold uppercase tracking-wide text-brand-50">
                UI Prototype
              </span>
              <h2 className="mt-5 text-2xl font-bold leading-snug">
                Smart nutrition planning for Bangladeshi households
              </h2>
              <p className="mt-3 text-sm leading-relaxed text-brand-100">
                Plan balanced, budget-friendly food baskets designed around household needs and local market prices.
              </p>
            </div>
            <p className="text-xs text-brand-100/90 leading-relaxed border-t border-brand-600/60 pt-4">
              Note: This authentication flow is a frontend-only prototype. No backend is connected and no credentials are stored.
            </p>
          </aside>

          <section className="md:col-span-3 p-6 sm:p-8 lg:p-10">
            <div className="mb-6">
              <h1 className="text-2xl font-bold tracking-tight text-slate-900">
                {title}
              </h1>
              <p className="mt-1.5 text-sm text-slate-600">{subtitle}</p>
            </div>

            <div
              role="note"
              className="mb-6 rounded-lg border border-amber-200 bg-amber-50 px-3.5 py-2.5 text-xs text-amber-900 leading-relaxed md:hidden"
            >
              <strong>Prototype only:</strong> No backend is connected. No accounts are created or authenticated.
            </div>

            {children}
          </section>
        </div>
      </main>
    </div>
  );
}
