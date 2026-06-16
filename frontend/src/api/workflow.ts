import { useEffect, useRef, useState } from "react";
import { BASE_URL } from "./client";
import type { WorkflowStepEvent } from "../types";

export function useWorkflowStream(sessionId: string, runId: string | null) {
  const [events, setEvents] = useState<WorkflowStepEvent[]>([]);
  const [isDone, setIsDone] = useState(false);
  const [doneStatus, setDoneStatus] = useState<"completed" | "failed" | null>(null);
  const [error, setError] = useState<string | null>(null);
  const sourceRef = useRef<EventSource | null>(null);

  useEffect(() => {
    if (!runId) return;

    setEvents([]);
    setIsDone(false);
    setDoneStatus(null);
    setError(null);

    const url = `${BASE_URL}/api/sessions/${sessionId}/runs/${runId}/events`;
    const es = new EventSource(url);
    sourceRef.current = es;

    es.onmessage = (e) => {
      try {
        const event: WorkflowStepEvent = JSON.parse(e.data);
        if (event.type === "done") {
          setDoneStatus(event.status as "completed" | "failed");
          setIsDone(true);
          if (event.error) setError(event.error);
          es.close();
        } else {
          setEvents((prev) => [...prev, event]);
        }
      } catch {}
    };

    es.onerror = () => {
      setError("Connection to the workflow stream was lost.");
      es.close();
    };

    return () => {
      es.close();
      sourceRef.current = null;
    };
  }, [sessionId, runId]);

  return { events, isDone, doneStatus, streamError: error };
}
