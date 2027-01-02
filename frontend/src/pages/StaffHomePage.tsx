import { ShieldCheck } from 'lucide-react';


export function StaffHomePage() {

  return (
    <section>

      <h1 className="text-2xl font-bold text-slate-900">
        Staff Home
      </h1>

      <div className="card mt-6 p-6">

        <div className="flex items-center gap-3">

          <div className="rounded-lg bg-emerald-50 p-3">
            <ShieldCheck className="h-6 w-6 text-emerald-700" />
          </div>

          <div>

            <h2 className="font-semibold text-slate-900">
              Authentication Successful
            </h2>

            <p className="mt-1 text-sm text-slate-600">
              You are signed in to the staff portal.
            </p>

          </div>

        </div>

      </div>

    </section>
  );
}