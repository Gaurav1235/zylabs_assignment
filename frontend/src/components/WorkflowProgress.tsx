import type { WorkflowStepEvent } from "../types";
import { NODE_LABELS } from "../types";

const NODE_ORDER = ["planner", "research", "analysis", "quality_check", "report_generation"];

interface Props {
  events: WorkflowStepEvent[];
  isDone: boolean;
  doneStatus: "completed" | "failed" | null;
  streamError: string | null;
}

function StatusIcon({ status }: { status: string }) {
  if (status === "completed" || status === "completed_with_fallback") {
    return (
      <span className="flex items-center justify-center w-6 h-6 rounded-full bg-green-100 text-green-600">
        <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M5 13l4 4L19 7" />
        </svg>
      </span>
    );
  }
  if (status === "completed_with_errors") {
    return (
      <span className="flex items-center justify-center w-6 h-6 rounded-full bg-yellow-100 text-yellow-600">
        <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01" />
        </svg>
      </span>
    );
  }
  if (status === "running") {
    return (
      <span className="flex items-center justify-center w-6 h-6 rounded-full bg-brand-100">
        <svg className="animate-spin w-4 h-4 text-brand-600" viewBox="0 0 24 24" fill="none">
          <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
          <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" />
        </svg>
      </span>
    );
  }
  return <span className="flex items-center justify-center w-6 h-6 rounded-full bg-gray-100 text-gray-400 text-xs">•</span>;
}

export default function WorkflowProgress({ events, isDone, doneStatus, streamError }: Props) {
  const completedNodes = new Set(events.map((e) => e.node));
  const lastEvent = events[events.length - 1];
  const activeNode = !isDone && lastEvent ? lastEvent.node : null;

  return (
    <div className="bg-white rounded-xl border border-gray-200 p-6">
      <h2 className="text-sm font-semibold text-gray-700 mb-5 uppercase tracking-wide">Research Progress</h2>

      <div className="space-y-3">
        {NODE_ORDER.map((node, i) => {
          const isDoneNode = completedNodes.has(node);
          const isActive = activeNode === node;
          const nodeEvents = events.filter((e) => e.node === node);
          const lastNodeEvent = nodeEvents[nodeEvents.length - 1];
          const iterationEvents = events.filter((e) => e.node === "research").length;

          return (
            <div key={`${node}-${i}`} className="flex items-start gap-3">
              <div className="pt-0.5">
                <StatusIcon status={isDoneNode ? (lastNodeEvent?.status ?? "completed") : isActive ? "running" : "pending"} />
              </div>
              <div className="flex-1 min-w-0">
                <p className={`text-sm font-medium ${isDoneNode || isActive ? "text-gray-900" : "text-gray-400"}`}>
                  {NODE_LABELS[node] ?? node}
                  {node === "research" && iterationEvents > 1 && (
                    <span className="ml-2 text-xs text-brand-600 font-normal">({iterationEvents} passes)</span>
                  )}
                </p>
                {lastNodeEvent?.summary && (
                  <p className="text-xs text-gray-500 mt-0.5 truncate">{lastNodeEvent.summary}</p>
                )}
              </div>
            </div>
          );
        })}
      </div>

      {isDone && (
        <div className={`mt-5 rounded-lg px-4 py-3 text-sm font-medium ${doneStatus === "completed" ? "bg-green-50 text-green-700" : "bg-red-50 text-red-700"}`}>
          {doneStatus === "completed" ? "✓ Research complete — report is ready" : "✗ Workflow failed"}
        </div>
      )}

      {streamError && !isDone && (
        <p className="mt-4 text-xs text-red-500">{streamError}</p>
      )}
    </div>
  );
}
