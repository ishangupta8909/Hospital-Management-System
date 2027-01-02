import { useEffect, useState } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { ApiError, api } from "./api/client";
import { Layout } from "./components/Layout";
import { AdmitPage } from "./pages/AdmitPage";
import { AdmissionsPage } from "./pages/AdmissionsPage";
import { AdmissionDetailPage } from "./pages/AdmissionDetailPage";
import { LandingPage } from "./pages/LandingPage";
import { StaffLoginPage } from "./pages/StaffLoginPages";
import { DoctorsPage } from "./pages/DoctorsPage";
import { DashboardPage } from './pages/DashboardPage';
import { WardsPage } from "./pages/WardsPage";

type SessionState =
  | { status: "checking" }
  | { status: "signed-out" }
  | { status: "unavailable" }
  | { status: "authenticated"; clinicName: string };

export default function App() {
  const [session, setSession] = useState<SessionState>({
    status: "checking",
  });

  const [retryCount, setRetryCount] = useState(0);

  useEffect(() => {
    let active = true;

    api
      .me()
      .then((response) => {
        if (!active) return;

        if (response.authenticated && response.role === "staff") {
          setSession({
            status: "authenticated",
            clinicName: response.clinic_name,
          });
        } else {
          setSession({
            status: "signed-out",
          });
        }
      })
      .catch((error: unknown) => {
        if (!active) return;

        if (error instanceof ApiError && error.status === 401) {
          setSession({
            status: "signed-out",
          });
        } else {
          setSession({
            status: "unavailable",
          });
        }
      });

    return () => {
      active = false;
    };
  }, [retryCount]);

  const retrySessionCheck = () => {
    setSession({ status: "checking" });

    setRetryCount((count) => count + 1);
  };

  const sessionMessage = (
    <div
      className="flex min-h-screen flex-col
      items-center justify-center gap-4 px-4"
    >
      {session.status === "checking" ? (
        <p className="text-sm text-slate-500">Checking staff session...</p>
      ) : (
        <>
          <p role="alert" className="text-slate-700">
            Unable to verify the staff session. Check your backend connection.
          </p>

          <button
            type="button"
            className="btn-primary"
            onClick={retrySessionCheck}
          >
            Retry
          </button>
        </>
      )}
    </div>
  );

  return (
    <Routes>
      {/* Public landing page */}

      <Route path="/" element={<LandingPage />} />

      <Route path="/admit" element={<AdmitPage />} />

      {/* Staff login */}

      <Route
        path="/staff/login"
        element={
          session.status === "authenticated" ? (
            <Navigate to="/staff" replace />
          ) : session.status === "signed-out" ? (
            <StaffLoginPage
              onSuccess={(clinicName) => {
                setSession({
                  status: "authenticated",
                  clinicName,
                });
              }}
            />
          ) : (
            sessionMessage
          )
        }
      />

      {/* Protected staff routes */}

      <Route
        path="/staff"
        element={
          session.status === "authenticated" ? (
            <Layout
              clinicName={session.clinicName}
              onLogout={() => {
                setSession({
                  status: "signed-out",
                });
              }}
            />
          ) : session.status === "signed-out" ? (
            <Navigate to="/staff/login" replace />
          ) : (
            sessionMessage
          )
        }
      >
        <Route index element={<DashboardPage />} />

        <Route path="admissions" element={<AdmissionsPage />} />

        <Route path="admissions/:id" element={<AdmissionDetailPage />} />

        <Route path="doctors" element={<DoctorsPage />} />

        <Route path="wards" element={<WardsPage />} />
      </Route>

      {/* Fallback route */}

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
