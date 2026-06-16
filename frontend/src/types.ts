export interface Session {
  id: string;
  company_name: string;
  website: string;
  objective: string;
  status: "created" | "running" | "completed" | "failed";
  created_at: string;
  updated_at: string;
}

export interface WorkflowRun {
  id: string;
  status: "pending" | "running" | "completed" | "failed";
  current_node: string | null;
  iteration: number;
  error: string | null;
  started_at: string;
  completed_at: string | null;
}

export interface SessionDetail extends Session {
  latest_run: WorkflowRun | null;
  report: Report | null;
}

export interface Report {
  company_overview: string;
  products_services: string;
  target_customers: string;
  business_signals: string;
  risks_challenges: string;
  discovery_questions: string[];
  outreach_strategy: string;
  unknowns: string[];
  sources: Source[];
}

export interface Source {
  url: string;
  title: string;
  type: "website" | "search";
}

export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
  created_at: string;
}

export interface WorkflowStepEvent {
  type: "step" | "done";
  node?: string;
  status?: string;
  summary?: string | null;
  timestamp?: string;
  error?: string | null;
}

export const NODE_LABELS: Record<string, string> = {
  planner: "Planning Research",
  research: "Gathering Research",
  analysis: "Analyzing Data",
  quality_check: "Quality Review",
  report_generation: "Generating Report",
};
