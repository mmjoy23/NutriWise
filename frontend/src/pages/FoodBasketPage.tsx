import { useState, type FormEvent } from 'react';
import { TextInput } from '../components/TextInput.tsx';

type AlgorithmOption = 'exact' | 'ga' | 'sa';

interface AlgorithmChoice {
  id: AlgorithmOption;
  label: string;
  description: string;
}

const ALGORITHM_CHOICES: AlgorithmChoice[] = [
  {
    id: 'exact',
    label: 'Exact Solver (LP / MILP)',
    description: 'Reference mathematical optimum using PuLP (pending NW-02 approval).',
  },
  {
    id: 'ga',
    label: 'Genetic Algorithm (GA)',
    description: 'Population-based heuristic with fixed-seed reproducibility.',
  },
  {
    id: 'sa',
    label: 'Simulated Annealing (SA)',
    description: 'Trajectory-based heuristic with cooling schedule and fixed seed.',
  },
];

interface FormErrors {
  householdSize?: string;
  budgetBdt?: string;
}

export function FoodBasketPage() {
  const [householdSize, setHouseholdSize] = useState('4');
  const [budgetBdt, setBudgetBdt] = useState('');
  const [algorithm, setAlgorithm] = useState<AlgorithmOption>('ga');
  const [errors, setErrors] = useState<FormErrors>({});
  const [statusMessage, setStatusMessage] = useState<string | null>(null);

  function validateForm(): FormErrors {
    const nextErrors: FormErrors = {};

    const trimmedSize = householdSize.trim();
    if (!trimmedSize) {
      nextErrors.householdSize = 'Enter the household size (adult-equivalent count).';
    } else {
      const parsedSize = Number(trimmedSize);
      if (!Number.isFinite(parsedSize) || !Number.isInteger(parsedSize) || parsedSize < 1) {
        nextErrors.householdSize = 'Household size must be a whole number of at least 1.';
      }
    }

    const trimmedBudget = budgetBdt.trim();
    if (!trimmedBudget) {
      nextErrors.budgetBdt = 'Enter a daily food budget in BDT.';
    } else {
      const parsedBudget = Number(trimmedBudget);
      if (!Number.isFinite(parsedBudget) || parsedBudget <= 0) {
        nextErrors.budgetBdt = 'Daily budget must be a positive number greater than 0.';
      }
    }

    return nextErrors;
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const validationErrors = validateForm();
    setErrors(validationErrors);

    if (Object.keys(validationErrors).length > 0) {
      setStatusMessage(null);
      return;
    }

    const selectedAlgo = ALGORITHM_CHOICES.find((item) => item.id === algorithm)?.label ?? algorithm;
    setStatusMessage(
      `Inputs validated (Household: ${householdSize.trim()}, Budget: ${Number(budgetBdt.trim()).toFixed(2)} BDT, Algorithm: ${selectedAlgo}). No optimization was run because the backend API and verified dataset are not yet connected.`
    );
  }

  function handleReset() {
    setHouseholdSize('4');
    setBudgetBdt('');
    setAlgorithm('ga');
    setErrors({});
    setStatusMessage(null);
  }

  return (
    <div className="space-y-6">
      {/* Prototype disclaimer banner */}
      <div
        role="status"
        className="rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900"
      >
        <p className="font-semibold">UI-Only Prototype — Backend Not Connected</p>
        <p className="mt-0.5 text-amber-800 leading-relaxed">
          This page validates household and budget inputs locally only. No market dataset is loaded and no optimization engine is executed yet.
        </p>
      </div>

      {/* Main configuration card */}
      <section className="rounded-2xl border border-slate-200 bg-white p-6 sm:p-8 shadow-sm">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <span className="inline-flex items-center rounded-full bg-brand-100 px-3 py-1 text-xs font-semibold uppercase tracking-wide text-brand-800">
              Configuration
            </span>
            <h2 className="mt-3 text-2xl font-bold tracking-tight text-slate-900">
              Food Basket Request
            </h2>
            <p className="mt-1.5 text-sm text-slate-600 max-w-2xl leading-relaxed">
              Configure a one-day household food basket optimization request. Exact, GA, and SA solvers will run against the exact same approved model and dataset once integrated.
            </p>
          </div>
        </div>

        <form onSubmit={handleSubmit} noValidate className="mt-6 space-y-6">
          <div className="grid grid-cols-1 gap-5 sm:grid-cols-2">
            <TextInput
              id="household-size"
              label="Household size (adult-equivalents)"
              type="number"
              inputMode="numeric"
              min={1}
              step={1}
              value={householdSize}
              onChange={(event) => {
                setHouseholdSize(event.target.value);
                if (errors.householdSize) {
                  setErrors((prev) => ({ ...prev, householdSize: undefined }));
                }
                setStatusMessage(null);
              }}
              placeholder="e.g., 4"
              error={errors.householdSize}
            />

            <TextInput
              id="daily-budget-bdt"
              label="Daily food budget (BDT)"
              type="number"
              inputMode="decimal"
              min={0}
              step="0.01"
              value={budgetBdt}
              onChange={(event) => {
                setBudgetBdt(event.target.value);
                if (errors.budgetBdt) {
                  setErrors((prev) => ({ ...prev, budgetBdt: undefined }));
                }
                setStatusMessage(null);
              }}
              placeholder="e.g., 350"
              error={errors.budgetBdt}
            />
          </div>

          <fieldset>
            <legend className="text-sm font-medium text-slate-700 mb-2.5">
              Optimization algorithm
            </legend>
            <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
              {ALGORITHM_CHOICES.map((choice) => {
                const isSelected = algorithm === choice.id;
                return (
                  <label
                    key={choice.id}
                    className={`relative flex cursor-pointer flex-col rounded-xl border p-4 transition-colors focus-within:ring-2 focus-within:ring-brand-600 ${
                      isSelected
                        ? 'border-brand-600 bg-brand-50/70'
                        : 'border-slate-200 bg-white hover:border-slate-300'
                    }`}
                  >
                    <span className="flex items-center gap-2.5">
                      <input
                        type="radio"
                        name="algorithm"
                        value={choice.id}
                        checked={isSelected}
                        onChange={() => {
                          setAlgorithm(choice.id);
                          setStatusMessage(null);
                        }}
                        className="h-4 w-4 text-brand-700 focus:ring-brand-600"
                      />
                      <span className="text-sm font-semibold text-slate-900">
                        {choice.label}
                      </span>
                    </span>
                    <span className="mt-2 text-xs text-slate-600 leading-relaxed pl-6">
                      {choice.description}
                    </span>
                  </label>
                );
              })}
            </div>
          </fieldset>

          {statusMessage && (
            <div
              role="status"
              aria-live="polite"
              className="rounded-xl border border-brand-100 bg-brand-50 px-4 py-3 text-sm text-brand-800 leading-relaxed"
            >
              {statusMessage}
            </div>
          )}

          <div className="flex flex-wrap items-center gap-3 pt-1">
            <button
              type="submit"
              className="rounded-lg bg-brand-700 px-5 py-2.5 text-sm font-semibold text-white hover:bg-brand-800 transition-colors focus:outline-none focus:ring-2 focus:ring-brand-600 focus:ring-offset-2"
            >
              Validate Request (Prototype)
            </button>
            <button
              type="button"
              onClick={handleReset}
              className="rounded-lg border border-slate-300 bg-white px-4 py-2.5 text-sm font-medium text-slate-700 hover:bg-slate-50 transition-colors focus:outline-none focus:ring-2 focus:ring-brand-600 focus:ring-offset-2"
            >
              Reset
            </button>
          </div>
        </form>
      </section>

      {/* Food items empty state */}
      <section className="rounded-2xl border border-slate-200 bg-white p-6 sm:p-8 shadow-sm">
        <h3 className="text-lg font-semibold text-slate-900">
          Eligible Food Items
        </h3>
        <p className="mt-1 text-sm text-slate-600">
          Verified items, food states (raw/cooked), purchase units, and BDT prices will appear here after the prepared dataset is approved and connected.
        </p>

        <div className="mt-5 rounded-xl border border-dashed border-slate-300 bg-slate-50 px-6 py-10 text-center">
          <p className="text-sm font-medium text-slate-800">
            No verified market dataset loaded yet
          </p>
          <p className="mt-1.5 text-xs text-slate-500 max-w-md mx-auto leading-relaxed">
            Synthetic test fixtures are reserved strictly for automated tests and are never displayed as real Bangladesh market prices.
          </p>
        </div>
      </section>
    </div>
  );
}
