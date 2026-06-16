import client from "./client";
import type { Session, SessionDetail } from "../types";

export async function listSessions(): Promise<Session[]> {
  const res = await client.get<Session[]>("/sessions");
  return res.data;
}

export async function getSession(id: string): Promise<SessionDetail> {
  const res = await client.get<SessionDetail>(`/sessions/${id}`);
  return res.data;
}

export async function createSession(payload: {
  company_name: string;
  website: string;
  objective: string;
}): Promise<Session> {
  const res = await client.post<Session>("/sessions", payload);
  return res.data;
}

export async function startRun(sessionId: string): Promise<{ run: import("../types").WorkflowRun }> {
  const res = await client.post(`/sessions/${sessionId}/runs`);
  return res.data;
}
