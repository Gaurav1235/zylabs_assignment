import client from "./client";
import type { ChatMessage } from "../types";

export async function getChatHistory(sessionId: string): Promise<ChatMessage[]> {
  const res = await client.get<ChatMessage[]>(`/sessions/${sessionId}/chat`);
  return res.data;
}

export async function sendChatMessage(sessionId: string, message: string): Promise<ChatMessage> {
  const res = await client.post<ChatMessage>(`/sessions/${sessionId}/chat`, { message });
  return res.data;
}
