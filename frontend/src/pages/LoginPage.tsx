import { useEffect, useRef, useState, type FormEvent } from 'react';
import { AuthLayout } from '../components/AuthLayout.tsx';
import { PasswordInput } from '../components/PasswordInput.tsx';
import { TextInput } from '../components/TextInput.tsx';

interface LoginPageProps {
  onNavigateRegister: () => void;
  onBackHome: () => void;
}

interface FormErrors {
  email?: string;
  password?: string;
}

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export function LoginPage({ onNavigateRegister, onBackHome }: LoginPageProps) {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [rememberMe, setRememberMe] = useState(false);
  const [errors, setErrors] = useState<FormErrors>({});
  const [submitting, setSubmitting] = useState(false);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [forgotNote, setForgotNote] = useState(false);
  const timerRef = useRef<number | null>(null);

  useEffect(() => {
    return () => {
      if (timerRef.current !== null) {
        window.clearTimeout(timerRef.current);
      }
    };
  }, []);

  function validate(): FormErrors {
    const next: FormErrors = {};
    if (!email.trim()) {
      next.email = 'Email address is required.';
    } else if (!EMAIL_PATTERN.test(email.trim())) {
      next.email = 'Enter a valid email address (e.g., name@example.com).';
    }
    if (!password) {
      next.password = 'Password is required.';
    }
    return next;
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setStatusMessage(null);
    setForgotNote(false);

    const validationErrors = validate();
    setErrors(validationErrors);
    if (Object.keys(validationErrors).length > 0) {
      const firstId = validationErrors.email ? 'login-email' : 'login-password';
      document.getElementById(firstId)?.focus();
      return;
    }

    setSubmitting(true);
    if (timerRef.current !== null) {
      window.clearTimeout(timerRef.current);
    }
    timerRef.current = window.setTimeout(() => {
      timerRef.current = null;
      setSubmitting(false);
      setStatusMessage(
        'Form validated successfully (prototype only). No backend is connected, so you were not actually signed in.',
      );
    }, 400);
  }

  return (
    <AuthLayout
      title="Welcome back"
      subtitle="Sign in to continue to NutriWise."
      onBackHome={onBackHome}
    >
      <form onSubmit={handleSubmit} noValidate className="space-y-4">
        <TextInput
          id="login-email"
          label="Email address"
          type="email"
          autoComplete="email"
          placeholder="you@example.com"
          value={email}
          onChange={(e) => {
            setEmail(e.target.value);
            if (statusMessage) setStatusMessage(null);
            if (errors.email) setErrors((prev) => ({ ...prev, email: undefined }));
          }}
          error={errors.email}
          required
        />

        <PasswordInput
          id="login-password"
          label="Password"
          autoComplete="current-password"
          placeholder="Enter your password"
          value={password}
          onChange={(e) => {
            setPassword(e.target.value);
            if (statusMessage) setStatusMessage(null);
            if (errors.password) setErrors((prev) => ({ ...prev, password: undefined }));
          }}
          error={errors.password}
          required
        />

        <div className="flex items-center justify-between pt-1">
          <label
            htmlFor="login-remember"
            className="inline-flex items-center gap-2 text-sm text-slate-700 cursor-pointer select-none"
          >
            <input
              id="login-remember"
              type="checkbox"
              checked={rememberMe}
              onChange={(e) => setRememberMe(e.target.checked)}
              className="h-4 w-4 rounded border-slate-300 text-brand-700 focus:ring-brand-600"
            />
            Remember me
          </label>

          <button
            type="button"
            onClick={() => setForgotNote(true)}
            className="text-sm font-medium text-brand-700 hover:text-brand-800 hover:underline focus:outline-none focus:ring-2 focus:ring-brand-600 rounded px-1"
          >
            Forgot password?
          </button>
        </div>

        {forgotNote && (
          <p
            role="status"
            className="rounded-lg border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-xs text-slate-700"
          >
            Password reset is visual only in this prototype. No email or request was sent.
          </p>
        )}

        {statusMessage && (
          <div
            role="status"
            className="rounded-lg border border-brand-200 bg-brand-50 px-3.5 py-3 text-sm text-brand-800"
          >
            {statusMessage}
          </div>
        )}

        <button
          type="submit"
          disabled={submitting}
          className="w-full rounded-lg bg-brand-700 px-4 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-brand-800 disabled:opacity-60 disabled:cursor-not-allowed transition-colors focus:outline-none focus:ring-2 focus:ring-brand-600 focus:ring-offset-2"
        >
          {submitting ? 'Checking form...' : 'Sign In'}
        </button>
      </form>

      <p className="mt-6 text-center text-sm text-slate-600">
        Don&apos;t have an account?{' '}
        <button
          type="button"
          onClick={onNavigateRegister}
          className="font-semibold text-brand-700 hover:text-brand-800 hover:underline focus:outline-none focus:ring-2 focus:ring-brand-600 rounded px-1"
        >
          Create account
        </button>
      </p>
    </AuthLayout>
  );
}
