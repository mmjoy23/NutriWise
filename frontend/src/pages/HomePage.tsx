interface HomePageProps {
  onNavigateLogin: () => void;
  onNavigateRegister: () => void;
  onEnterWorkspace: () => void;
}

export function HomePage({
  onNavigateLogin,
  onNavigateRegister,
  onEnterWorkspace,
}: HomePageProps) {
  return (
    <main className="min-h-screen bg-gradient-to-b from-brand-50 to-white px-6 py-16 flex items-center justify-center">
      <section className="max-w-2xl w-full rounded-2xl border border-brand-100 bg-white p-10 shadow-sm text-center">
        <span className="inline-flex items-center rounded-full bg-brand-100 px-3 py-1 text-xs font-semibold uppercase tracking-wide text-brand-800">
          Initial Frontend Setup
        </span>

        <h1 className="mt-5 text-4xl font-bold tracking-tight text-slate-900">
          Nutri<span className="text-brand-700">Wise</span>
        </h1>

        <p className="mt-4 text-lg leading-relaxed text-slate-600">
          Budget-based nutritional food basket optimization for Bangladeshi households.
        </p>

        <div className="mt-8 flex flex-col sm:flex-row items-center justify-center gap-3">
          <button
            type="button"
            onClick={onNavigateLogin}
            className="w-full sm:w-auto rounded-lg bg-brand-700 px-6 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-brand-800 transition-colors focus:outline-none focus:ring-2 focus:ring-brand-600 focus:ring-offset-2"
          >
            Sign In
          </button>
          <button
            type="button"
            onClick={onNavigateRegister}
            className="w-full sm:w-auto rounded-lg border border-brand-700 px-6 py-2.5 text-sm font-semibold text-brand-700 hover:bg-brand-50 transition-colors focus:outline-none focus:ring-2 focus:ring-brand-600 focus:ring-offset-2"
          >
            Create Account
          </button>
          <button
            type="button"
            onClick={onEnterWorkspace}
            className="w-full sm:w-auto rounded-lg border border-slate-300 px-6 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50 transition-colors focus:outline-none focus:ring-2 focus:ring-brand-600 focus:ring-offset-2"
          >
            Preview App Shell
          </button>
        </div>

        <div className="mt-8 rounded-xl bg-brand-50 px-5 py-4 text-sm text-brand-800">
          The frontend development environment is ready. Application features and API integration will be added in upcoming tasks.
        </div>
      </section>
    </main>
  );
}
