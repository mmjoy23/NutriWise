import { useEffect, useRef, useState, type FormEvent } from 'react';
import { AuthLayout } from '../components/AuthLayout.tsx';
import { PasswordInput } from '../components/PasswordInput.tsx';
import { TextInput } from '../components/TextInput.tsx';

interface RegisterPageProps {
  onNavigateLogin: () => void;
  onBackHome: () => void;
}

interface FormErrors {
  fullName?: string;
  email?: string;
  password?: string;
  confirmPassword?: string;
}

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const MIN_PASSWORD_LENGTH = 8;

export function RegisterPage({ onNavigateLogin, onBackHome }: RegisterPageProps) {
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [errors, setErrors] = useState<FormErrors>({});
  const [submitting, setSubmitting] = useState(false);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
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
    if (!fullName.trim()) {
      next.fullName = 'Full name is required.';
    }
    if (!email.trim()) {
      next.email = 'Email address is required.';
    } else if (!EMAIL_PATTERN.test(email.trim())) {
      next.email = 'Enter a valid email address (e.g., name@example.com).';
    }
    if (!password) {
      next.password = 'Password is required.';
    } else if (password.length < MIN_PASSWORD_LENGTH) {
      next.password = `Password must be at least ${MIN_PASSWORD_LENGTH} characters.`;
    }
    if (!confirmPassword) {
      next.confirmPassword = 'Please confirm your password.';
    } else if (password !== confirmPassword) {
      next.confirmPassword = 'Passwords do not match.';
    }
    return next;
  }

  function focusFirstInvalid(validationErrors: FormErrors) {
    const order: Array<[keyof FormErrors, string]> = [
      ['fullName', 'register-name'],
      ['email', 'register-email'],
      ['password', 'register-password'],
      ['confirmPassword', 'register-confirm-password'],
    ];
    for (const [key, id] of order) {
      if (validationErrors[key]) {
        document.getElementById(id)?.focus();
        break;
      }
    }
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setStatusMessage(null);

    const validationErrors = validate();
    setErrors(validationErrors);
    if (Object.keys(validationErrors).length > 0) {
      focusFirstInvalid(validationErrors);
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
        'Registration form validated (prototype only). No backend is connected, so no account was actually created.',
      );
    }, 400);
  }

  return (
    <AuthLayout
      title="Create your account"
      subtitle="Set up your NutriWise profile to get started."
      onBackHome={onBackHome}
    >
      <form onSubmit={handleSubmit} noValidate className="space-y-4">
        <TextInput
          id="register-name"
          label="Full name"
          type="text"
          autoComplete="name"
          placeholder="Your full name"
          value={fullName}
          onChange={(e) => {
            setFullName(e.target.value);
            if (statusMessage) setStatusMessage(null);
            if (errors.fullName) setErrors((prev) => ({ ...prev, fullName: undefined }));
          }}
          error={errors.fullName}
          required
        />

        <TextInput
          id="register-email"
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
          id="register-password"
          label="Password"
          autoComplete="new-password"
          placeholder="At least 8 characters"
          value={password}
          onChange={(e) => {
            const nextPassword = e.target.value;
            setPassword(nextPassword);
            if (statusMessage) setStatusMessage(null);
            setErrors((prev) => ({
              ...prev,
              password: undefined,
              confirmPassword:
                prev.confirmPassword === 'Passwords do not match.' && nextPassword === confirmPassword
                  ? undefined
                  : prev.confirmPassword,
            }));
          }}
          error={errors.password}
          required
        />

        <PasswordInput
          id="register-confirm-password"
          label="Confirm password"
          autoComplete="new-password"
          placeholder="Re-enter your password"
          value={confirmPassword}
          onChange={(e) => {
            setConfirmPassword(e.target.value);
            if (statusMessage) setStatusMessage(null);
            if (errors.confirmPassword) {
              setErrors((prev) => ({ ...prev, confirmPassword: undefined }));
            }
          }}
          error={errors.confirmPassword}
          required
        />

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
          {submitting ? 'Checking form...' : 'Create Account'}
        </button>
      </form>

      <p className="mt-6 text-center text-sm text-slate-600">
        Already have an account?{' '}
        <button
          type="button"
          onClick={onNavigateLogin}
          className="font-semibold text-brand-700 hover:text-brand-800 hover:underline focus:outline-none focus:ring-2 focus:ring-brand-600 rounded px-1"
        >
          Sign in
        </button>
      </p>
    </AuthLayout>
  );
}
