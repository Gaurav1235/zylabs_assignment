import { useCallback, useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { getSession, startRun } from "../api/sessions";
import { useWorkflowStream } from "../api/workflow";
import ChatPanel from "../components/ChatPanel";
import ErrorState from "../components/ErrorState";
import LoadingState from "../components/LoadingState";
import ReportView from "../components/ReportView";
import WorkflowProgress from "../components/WorkflowProgress";
import type { Report, SessionDetail, WorkflowRun } from "../types";

type Tab = "report" | "chat";

export default function SessionDetailPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();

  const [session, setSession] = useState<SessionDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [runError, setRunError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<Tab>("report");
  const [activeRunId, setActiveRunId] = useState<string | null>(null);
  const [report, setReport] = useState<Report | null>(null);

  const { events, isDone, doneStatus, streamError } = useWorkflowStream(id!, activeRunId);

  const load = useCallback(() => {
    if (!id) return;
    setLoading(true);
    getSession(id)
      .then((s) => {
        setSession(s);
        if (s.report) setReport(s.report);
        if (s.latest_run?.status === "running" && s.latest_run.id) {
          setActiveRunId(s.latest_run.id);
        }
      })
      .catch(() => setLoadError("Failed to load session."))
      .finally(() => setLoading(false));
  }, [id]);

  useEffect(() => {
    load();
  }, [load]);

  // When SSE stream completes successfully, reload session to get the report
  useEffect(() => {
    if (isDone && doneStatus === "completed") {
      getSession(id!)
        .then((s) => {
          setSession(s);
          if (s.report) setReport(s.report);
        })
        .catch(() => {});
    }
  }, [isDone, doneStatus, id]);

  const handleStartRun = async () => {
    if (!session) return;
    setRunError(null);
    try {
      const { run } = await startRun(session.id);
      setActiveRunId(run.id);
      setSession((prev) => prev ? { ...prev, status: "running", latest_run: run as WorkflowRun } : prev);
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ?? "Failed to start research.";
      setRunError(msg);
    }
  };

  if (loading) return <LoadingState message="Loading session…" />;
  if (loadError || !session) return <ErrorState message={loadError ?? "Session not found"} onRetry={load} />;

  const isRunning = session.status === "running" || (activeRunId && !isDone);
  const isCompleted = isDone ? doneStatus === "completed" : session.status === "completed";
  const isFailed = isDone ? doneStatus === "failed" : session.status === "failed";
  const showProgress = isRunning || !!activeRunId;
  const showReport = isCompleted && (report || session.report);

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="bg-white border-b border-gray-200 sticky top-0 z-10">
        <div className="max-w-5xl mx-auto px-4 sm:px-6 py-4 flex items-center gap-4">
          <button onClick={() => navigate("/")} className="text-gray-400 hover:text-gray-700 transition-colors text-sm">
            ← Back
          </button>
          <div className="min-w-0 flex-1">
            <h1 className="text-base font-bold text-gray-900 truncate">{session.company_name}</h1>
            <p className="text-xs text-gray-400 truncate">{session.website}</p>
          </div>
          {session.status === "created" && (
            <button
              onClick={handleStartRun}
              className="px-4 py-2 bg-brand-600 text-white text-sm rounded-lg hover:bg-brand-700 transition-colors shrink-0"
            >
              Start Research
            </button>
          )}
        </div>
      </header>

      <main className="max-w-5xl mx-auto px-4 sm:px-6 py-6 space-y-6">
        <div className="bg-white rounded-xl border border-gray-200 px-5 py-4">
          <p className="text-xs text-gray-400 uppercase tracking-wide font-medium mb-1">Meeting Objective</p>
          <p className="text-sm text-gray-700">{session.objective}</p>
        </div>

        {runError && <p className="text-sm text-red-600 px-1">{runError}</p>}

        {showProgress && (
          <WorkflowProgress events={events} isDone={isDone} doneStatus={doneStatus} streamError={streamError} />
        )}

        {isFailed && !showProgress && (
          <ErrorState
            title="Research failed"
            message={session.latest_run?.error ?? "An unknown error occurred."}
            onRetry={handleStartRun}
          />
        )}

        {session.status === "created" && !isRunning && (
          <div className="bg-white rounded-xl border border-gray-200 p-10 text-center">
            <p className="text-gray-500 text-sm mb-4">Click "Start Research" to kick off the AI research workflow.</p>
          </div>
        )}

        {showReport && (
          <>
            <div className="flex gap-2 border-b border-gray-200">
              {(["report", "chat"] as Tab[]).map((tab) => (
                <button
                  key={tab}
                  onClick={() => setActiveTab(tab)}
                  className={`px-4 py-2.5 text-sm font-medium capitalize border-b-2 transition-colors -mb-px ${
                    activeTab === tab
                      ? "border-brand-600 text-brand-600"
                      : "border-transparent text-gray-500 hover:text-gray-700"
                  }`}
                >
                  {tab === "report" ? "Report" : "Follow-up Chat"}
                </button>
              ))}
            </div>

            {activeTab === "report" && <ReportView report={(report || session.report) as Report} />}
            {activeTab === "chat" && <ChatPanel sessionId={session.id} />}
          </>
        )}
      </main>
    </div>
  );
}
