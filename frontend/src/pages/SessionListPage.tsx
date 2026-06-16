import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { listSessions } from "../api/sessions";
import NewSessionForm from "../components/NewSessionForm";
import ErrorState from "../components/ErrorState";
import LoadingState from "../components/LoadingState";
import type { Session } from "../types";

const STATUS_COLORS: Record<string, string> = {
  created: "bg-gray-100 text-gray-600",
  running: "bg-blue-100 text-blue-600",
  completed: "bg-green-100 text-green-700",
  failed: "bg-red-100 text-red-600",
};

export default function SessionListPage() {
  const [sessions, setSessions] = useState<Session[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showForm, setShowForm] = useState(false);
  const navigate = useNavigate();

  const load = () => {
    setLoading(true);
    listSessions()
      .then(setSessions)
      .catch(() => setError("Failed to load sessions. Is the backend running?"))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, []);

  const handleCreated = (session: Session) => {
    navigate(`/sessions/${session.id}`);
  };

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="bg-white border-b border-gray-200 sticky top-0 z-10">
        <div className="max-w-5xl mx-auto px-4 sm:px-6 py-4 flex items-center justify-between">
          <div>
            <h1 className="text-lg font-bold text-gray-900">AI Research Copilot</h1>
            <p className="text-xs text-gray-400">Prepare for any sales meeting in minutes</p>
          </div>
          <button
            onClick={() => setShowForm(true)}
            className="px-4 py-2 bg-brand-600 text-white text-sm font-medium rounded-lg hover:bg-brand-700 transition-colors"
          >
            + New Research
          </button>
        </div>
      </header>

      <main className="max-w-5xl mx-auto px-4 sm:px-6 py-8">
        {showForm && (
          <div className="bg-white rounded-xl border border-gray-200 p-6 mb-8 shadow-sm">
            <h2 className="text-base font-semibold text-gray-900 mb-5">New Research Session</h2>
            <NewSessionForm onCreated={handleCreated} onCancel={() => setShowForm(false)} />
          </div>
        )}

        {loading ? (
          <LoadingState message="Loading sessions…" />
        ) : error ? (
          <ErrorState message={error} onRetry={load} />
        ) : sessions.length === 0 && !showForm ? (
          <div className="text-center py-24">
            <p className="text-gray-400 mb-4 text-sm">No research sessions yet.</p>
            <button
              onClick={() => setShowForm(true)}
              className="px-5 py-2.5 bg-brand-600 text-white text-sm rounded-lg hover:bg-brand-700 transition-colors"
            >
              Create your first research session
            </button>
          </div>
        ) : (
          <div className="space-y-3">
            <h2 className="text-sm font-semibold text-gray-500 uppercase tracking-wide mb-4">Session History</h2>
            {sessions.map((s) => (
              <button
                key={s.id}
                onClick={() => navigate(`/sessions/${s.id}`)}
                className="w-full text-left bg-white rounded-xl border border-gray-200 px-5 py-4 hover:border-brand-300 hover:shadow-sm transition-all"
              >
                <div className="flex items-start justify-between gap-4">
                  <div className="min-w-0">
                    <p className="font-semibold text-gray-900 truncate">{s.company_name}</p>
                    <p className="text-xs text-gray-400 mt-0.5 truncate">{s.website}</p>
                    <p className="text-sm text-gray-600 mt-1.5 line-clamp-2">{s.objective}</p>
                  </div>
                  <div className="flex flex-col items-end gap-2 shrink-0">
                    <span className={`text-xs font-medium px-2.5 py-1 rounded-full capitalize ${STATUS_COLORS[s.status] ?? "bg-gray-100 text-gray-600"}`}>
                      {s.status}
                    </span>
                    <span className="text-xs text-gray-400">
                      {new Date(s.created_at).toLocaleDateString()}
                    </span>
                  </div>
                </div>
              </button>
            ))}
          </div>
        )}
      </main>
    </div>
  );
}
