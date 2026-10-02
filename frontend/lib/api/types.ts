// frontend/lib/api/types.ts
// ============================================================
// TYPES DE OMAR (Knowledge & Meetings) - Déjà existants
// ============================================================

export type DocStatus = "pending" | "processing" | "indexed" | "failed";

export interface Document {
  file_id: string;
  status: DocStatus;
  kind: string;
  filename: string;
  chunk_count: number;
  error: string | null;
}

export interface SearchMatch {
  id: string;
  score: number;
  text: string;
  metadata: Record<string, unknown>;
}

export interface ActionItem {
  task: string;
  owner: string | null;
  context: string;
}

export interface MeetingProposal {
  org_id: string;
  source: string;
  transcript_chars: number;
  summary: string;
  action_items: ActionItem[];
  decisions: string[];
  risks: string[];
  topics: string[];
}

export interface Story {
  title: string;
  description: string;
  acceptance_criteria: string[];
  subtasks: string[];
}

export interface Epic {
  title: string;
  description: string;
  priority: string | null;
  stories: Story[];
}

export interface BacklogProposal {
  org_id: string;
  source: string;
  requirement_count: number;
  epics: Epic[];
}

export interface Citation {
  file_id: string | null;
  filename: string | null;
  snippet: string;
  score: number;
}

// ============================================================
// TYPES DE DOUA (Sprint Intelligence) - À AJOUTER
// ============================================================

// ── SPRINT TYPES ──────────────────────────────────────────────

export type SprintStatus = "planned" | "active" | "completed";

export interface Sprint {
  id: string;
  org_id: string;
  name: string;
  goal: string;
  status: SprintStatus;
  start_date: string;
  end_date: string;
  planned_points: number;
  completed_points: number;
  velocity_avg?: number;
  days_remaining?: number; 
}

export interface SprintMetrics {
  total_sprints: number;
  active_sprints: number;
  completed_sprints: number;
  sprints: Sprint[];
}

// ── AGENT TYPES ──────────────────────────────────────────────

// frontend/lib/api/types.ts

// ── AGENT TYPES ──────────────────────────────────────────────

export interface SprintPlan {
  org_id: string;
  sprint_name: string;
  goal: string;
  tickets: string[];
  estimated_points: number;
  risks: string[];
  // ✅ AJOUTER CES CHAMPS
  ticket_details?: Array<{
    key: string;
    title: string;
    url: string;
  }>;
  created_tickets?: Array<{
    key: string;
    self: string;
    fields?: {
      summary: string;
      customfield_10016?: number;
      priority?: { name: string };
      issuetype?: { name: string };
    };
  }>;
  summary?: string;
}


export interface GeneratedTicket {
  id: string;
  title: string;
  points: number;
  priority: "high" | "medium" | "low";
  type: "story" | "task" | "bug";
  accepted: boolean;
}

export interface AgentStreamLine {
  message: string;
  timestamp?: string;
}

// ── JIRA MCP TYPES ───────────────────────────────────────────

export interface JiraProject {
  id: string;
  key: string;
  name: string;
  self: string;
}

export interface JiraBoard {
  id: string;
  name: string;
  type: string;
  self: string;
}

export interface JiraTicket {
  id: string;
  key: string;
  self: string;
  summary: string;
  description?: string;
  status?: string;
  priority?: string;
  story_points?: number;
}

// ── API RESPONSE TYPES ───────────────────────────────────────

export interface ApiResponse<T> {
  status: string;
  data?: T;
  error?: string;
}

export interface GeneratePlanResponse {
  status: "success" | "error";
  plan: SprintPlan;
}



// ============================================================
// TYPES POUR SPRINT RISK (à ajouter à la fin)
// ============================================================

// ============================================================
// TYPES POUR SPRINT RISK
// ============================================================

export interface RiskAlert {
  type: string;
  message: string;
  severity: string;
  ticket_key?: string;
}

export type RiskLevel = "low" | "medium" | "high" | "critical";

export interface RiskReport {
  org_id: string;
  sprint_id: string;
  delivery_probability: number;
  velocity_actual: number;
  velocity_target: number;
  risk_level: RiskLevel;
  alerts: RiskAlert[];
  scope_suggestions: string[];
  summary: string;
  generated_at?: string;
}

export interface RiskAnalysisResponse {
  status: string;
  report: RiskReport;
  sprint?: Sprint;
}

export interface AnalyzeRiskResponse {
  status: "success" | "error";
  report: RiskReport;
}

export interface BurnPoint {
  day: string;
  ideal: number;
  actual: number | null;
}