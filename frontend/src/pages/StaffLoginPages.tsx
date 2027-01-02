import { Lock } from 'lucide-react';
import { type FormEvent, useState } from 'react';
import { Link } from 'react-router-dom';

import { api } from '../api/client';


interface StaffLoginPageProps {
  onSuccess: (clinicName: string) => void;
}


export function StaffLoginPage({
  onSuccess,
}: StaffLoginPageProps) {

  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);


  const handleSubmit = async (event: FormEvent) => {

    event.preventDefault();

    if (loading) return;

    setError('');
    setLoading(true);

    try {

      await api.login(password);

      // Confirm that the browser has accepted the session cookie.
      const session = await api.me();

      if (!session.authenticated || session.role !== 'staff') {
        throw new Error('Staff session could not be established.');
      }

      onSuccess(session.clinic_name);

    } catch (err) {

      setError(
        err instanceof Error
          ? err.message
          : 'Login failed.',
      );

    } finally {

      setPassword('');
      setLoading(false);
    }
  };


  return (
    <div className="flex min-h-screen items-center
      justify-center bg-slate-100 px-4">

      <div className="card w-full max-w-md p-8">

        <div className="mb-6 text-center">

          <div className="mx-auto mb-3 flex h-12 w-12
            items-center justify-center rounded-xl
            bg-brand-700 text-white">

            <Lock className="h-5 w-5" />

          </div>

          <h1 className="text-xl font-bold text-slate-900">
            Staff Portal Sign In
          </h1>

          <p className="mt-1 text-sm text-slate-500">
            Enter the clinic staff password.
          </p>

        </div>

        <form
          onSubmit={handleSubmit}
          className="space-y-4"
        >

          <div>

            <label
              className="field-label"
              htmlFor="staff-password"
            >
              Staff Password
            </label>

            <input
              id="staff-password"
              type="password"
              autoComplete="current-password"
              required
              value={password}
              onChange={(event) =>
                setPassword(event.target.value)
              }
              placeholder="Enter password"
              className="field-input"
              disabled={loading}
              maxLength={200}
            />

          </div>

          {error && (
            <div
              role="alert"
              className="rounded-lg border border-rose-200
                bg-rose-50 px-3.5 py-2.5
                text-sm text-rose-700"
            >
              {error}
            </div>
          )}

          <button
            type="submit"
            disabled={loading}
            className="btn-primary w-full"
          >
            {loading ? 'Signing in...' : 'Sign In'}
          </button>

        </form>

        <div className="mt-6 text-center text-xs text-slate-500">

          <Link
            to="/"
            className="font-medium text-brand-700 hover:underline"
          >
            ← Return Home
          </Link>

        </div>

      </div>
    </div>
  );
}