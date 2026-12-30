interface SummaryMetric {
  label: string;
  value: string;
  hint: string;
}

const SUMMARY_METRICS: SummaryMetric[] = [
  {
    label: 'Feasibility',
    value: 'Not run',
    hint: 'Awaiting solver execution',
  },
  {
    label: 'Total Cost',
    value: '— BDT',
    hint: 'Daily as-purchased total',
  },
  {
    label: 'Remaining Budget',
    value: '— BDT',
    hint: 'Budget minus total cost',
  },
  {
    label: 'Budget Utilization',
    value: '— %',
    hint: 'Share of daily budget used',
  },
  {
    label: 'Runtime',
    value: '— ms',
    hint: 'Measured wall-clock time',
  },
];

export function OptimizationResultsPage() {
  return (
    <div className="space-y-6">
      {/* Honest empty/not-connected banner */}
      <div
        role="status"
        className="rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900"
      >
        <p className="font-semibold">No Optimization Run Yet — Backend Not Connected</p>
        <p className="mt-0.5 text-amber-800 leading-relaxed">
          This view displays the planned result layout only. No real or mock optimization results are shown until the approved backend API is connected.
        </p>
      </div>

      {/* Summary metrics */}
      <section aria-labelledby="results-summary-heading">
        <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
          <h2 id="results-summary-heading" className="text-lg font-semibold text-slate-900">
            Run Summary
          </h2>
          <span className="inline-flex items-center rounded-full bg-brand-100 px-3 py-1 text-xs font-semibold uppercase tracking-wide text-brand-800">
            Empty State
          </span>
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-5">
          {SUMMARY_METRICS.map((metric) => (
            <div
              key={metric.label}
              className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm"
            >
              <p className="text-xs font-medium uppercase tracking-wide text-slate-500">
                {metric.label}
              </p>
              <p className="mt-2 text-xl font-bold text-slate-900">{metric.value}</p>
              <p className="mt-1 text-xs text-slate-500">{metric.hint}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Recommended food basket table */}
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <h3 className="text-lg font-semibold text-slate-900">
          Recommended Food Basket
        </h3>
        <p className="mt-1 text-sm text-slate-600">
          Selected items, food preparation states, purchase units, quantities, and itemized costs will appear here after an optimization run.
        </p>

        <div className="mt-4 overflow-x-auto rounded-xl border border-slate-200">
          <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
            <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wide text-slate-600">
              <tr>
                <th scope="col" className="px-4 py-3">Food Item</th>
                <th scope="col" className="px-4 py-3">State</th>
                <th scope="col" className="px-4 py-3">Unit</th>
                <th scope="col" className="px-4 py-3 text-right">Quantity</th>
                <th scope="col" className="px-4 py-3 text-right">Unit Price (BDT)</th>
                <th scope="col" className="px-4 py-3 text-right">Item Cost (BDT)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 bg-white">
              <tr>
                <td colSpan={6} className="px-4 py-10 text-center text-sm text-slate-500">
                  No basket items to display. Submit an optimization request once the backend API is available.
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      {/* Nutrient coverage table */}
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <h3 className="text-lg font-semibold text-slate-900">
          Nutrient Coverage &amp; Constraints
        </h3>
        <p className="mt-1 text-sm text-slate-600">
          Supplied nutrients compared against approved daily minimum and maximum targets, including any constraint violations.
        </p>

        <div className="mt-4 overflow-x-auto rounded-xl border border-slate-200">
          <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
            <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wide text-slate-600">
              <tr>
                <th scope="col" className="px-4 py-3">Nutrient</th>
                <th scope="col" className="px-4 py-3 text-right">Total Supplied</th>
                <th scope="col" className="px-4 py-3 text-right">Min Daily</th>
                <th scope="col" className="px-4 py-3 text-right">Max Daily</th>
                <th scope="col" className="px-4 py-3">Status / Violation</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 bg-white">
              <tr>
                <td colSpan={5} className="px-4 py-10 text-center text-sm text-slate-500">
                  No nutrient totals available yet. Unmet constraints and infeasibility details will be reported here explicitly.
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      {/* Solver metadata & disclaimer */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <h3 className="text-base font-semibold text-slate-900">
            Algorithm &amp; Run Metadata
          </h3>
          <dl className="mt-4 grid grid-cols-2 gap-x-4 gap-y-3 text-sm">
            <div>
              <dt className="text-xs font-medium text-slate-500">Algorithm</dt>
              <dd className="mt-0.5 font-medium text-slate-800">—</dd>
            </div>
            <div>
              <dt className="text-xs font-medium text-slate-500">Random Seed</dt>
              <dd className="mt-0.5 font-medium text-slate-800">—</dd>
            </div>
            <div>
              <dt className="text-xs font-medium text-slate-500">Solver Status</dt>
              <dd className="mt-0.5 font-medium text-slate-800">Not run</dd>
            </div>
            <div>
              <dt className="text-xs font-medium text-slate-500">Termination Reason</dt>
              <dd className="mt-0.5 font-medium text-slate-800">—</dd>
            </div>
          </dl>
        </section>

        <section className="rounded-2xl border border-slate-200 bg-slate-50 p-6">
          <h3 className="text-base font-semibold text-slate-900">
            Important Limitation
          </h3>
          <p className="mt-2 text-sm text-slate-600 leading-relaxed">
            NutriWise is a budget-based optimization and decision-support tool, not a medical diet planner. A recommended food basket does not guarantee that household members purchase, prepare, distribute, or consume the food, nor that they receive the modeled nutrients.
          </p>
        </section>
      </div>
    </div>
  );
}
