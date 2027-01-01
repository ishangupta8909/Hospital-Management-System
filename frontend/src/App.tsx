import { Link, Navigate, Route, Routes } from 'react-router-dom';

import { LandingPage } from './pages/LandingPage';

export default function App() {
  return (
    <Routes>

      <Route path="/" element={<LandingPage />} />

      <Route
        path="/staff"
        element={
          <main className="mx-auto max-w-xl p-8">
            <h1 className="text-2xl font-bold">
              Staff Portal
            </h1>

            <p className="mt-2 text-slate-600">
              Staff portal setup is in progress.
            </p>

            <Link to="/" className="btn-secondary mt-4">
              Return Home
            </Link>
          </main>
        }
      />

      <Route path="*" element={<Navigate to="/" replace />} />

    </Routes>
  );
}