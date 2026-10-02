// frontend/lib/api/agents.ts
import { AI_BASE, apiFetch } from "@/lib/api/client";
import { getActiveSprint, getSprintMetrics } from "@/lib/api/sprint";
import type {
  BacklogProposal,
  MeetingProposal,
  SprintPlan,
  RiskReport,
  GeneratePlanResponse,
  AnalyzeRiskResponse,
  RiskAnalysisResponse,
  Sprint,
} from "@/lib/api/types";

// ============================================================
// FONCTIONS DE OMAR (Knowledge & Meetings)
// ============================================================

export async function planFromPrd(input: {
  orgId?: string;
  prdText?: string;
  fileId?: string;
}): Promise<BacklogProposal> {
  const data = await apiFetch<{ proposal: BacklogProposal }>(AI_BASE, "/api/v1/agents/pm/plan", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      org_id: input.orgId ?? "default",
      prd_text: input.prdText,
      file_id: input.fileId,
    }),
  });
  return data.proposal;
}

export async function planMeeting(input: {
  orgId?: string;
  transcript?: string;
  file?: File;
}): Promise<MeetingProposal> {
  const body = new FormData();
  body.append("org_id", input.orgId ?? "default");
  if (input.transcript) body.append("transcript", input.transcript);
  if (input.file) body.append("file", input.file);
  const data = await apiFetch<{ proposal: MeetingProposal }>(
    AI_BASE,
    "/api/v1/agents/meeting/plan",
    { method: "POST", body },
  );
  return data.proposal;
}

// ============================================================
// FONCTIONS DE DOUA (Sprint Intelligence)
// ============================================================

// ── SCRUM MASTER AGENT ──────────────────────────────────────

/**
 * Génère un plan de sprint à partir du backlog Jira
 */
export async function generateSprintPlan(input: { orgId?: string; sprintId: string; sprintGoal: string; backlog: string[]; }): Promise<SprintPlan> { const data = await apiFetch<GeneratePlanResponse>( AI_BASE, "/api/v1/agents/scrum-master/plan", { method: "POST", headers: { "Content-Type": "application/json", }, body: JSON.stringify({ org_id: input.orgId ?? "default", sprint_id: input.sprintId, sprint_goal: input.sprintGoal, backlog: input.backlog, }), } ); return data.plan; }

/**
 * Analyse les messages du standup quotidien
 */
export async function analyzeStandup(input: {
  messages: string[];
  orgId?: string;
}): Promise<{
  status: string;
  blockers_created?: number;
  analysis?: Record<string, unknown>;
}> {
  return apiFetch(AI_BASE, "/api/v1/agents/scrum-master/analyze-standup", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      org_id: input.orgId ?? "default",
      messages: input.messages,
    }),
  });
}

// ── SPRINT RISK AGENT ───────────────────────────────────────

/**
 * Analyse les risques d'un sprint (POST avec données manuelles)
 */
export async function analyzeSprintRisk(input: {
  orgId?: string;
  sprintId: string;
  plannedPoints: number;
  completedPoints: number;
  daysRemaining: number;
}): Promise<RiskReport> {
  const data = await apiFetch<AnalyzeRiskResponse>(AI_BASE, "/api/v1/agents/risk/analyze", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      org_id: input.orgId ?? "default",
      sprint_id: input.sprintId,
      planned_points: input.plannedPoints,
      completed_points: input.completedPoints,
      days_remaining: input.daysRemaining,
    }),
  });
  return data.report;
}

/**
 * Récupère l'analyse de risque d'un sprint (GET)
 */
export async function getRiskAnalysis(
  sprintId: string,
  input: {
    orgId?: string;
    plannedPoints?: number;
    completedPoints?: number;
    daysRemaining?: number;
  } = {},
): Promise<RiskReport> {
  const params = new URLSearchParams({
    org_id: input.orgId ?? "default",
    planned_points: String(input.plannedPoints ?? 0),
    completed_points: String(input.completedPoints ?? 0),
    days_remaining: String(input.daysRemaining ?? 0),
  });
  const data = await apiFetch<AnalyzeRiskResponse>(
    AI_BASE,
    `/api/v1/agents/risk/${encodeURIComponent(sprintId)}?${params.toString()}`,
  );
  return data.report;
}

// ============================================================
// ✅ NOUVELLES FONCTIONS SPRINT RISK - AUTO (DEPUIS JIRA)
// ============================================================

/**
 * Analyse les risques du sprint actif (récupération automatique depuis Jira)
 * Utilise la route GET /api/v1/agents/risk/current
 * ✅ À utiliser dans le dashboard !
 */
export async function analyzeCurrentSprintRisk(
  orgId: string = "default",
): Promise<RiskAnalysisResponse> {
  return apiFetch<RiskAnalysisResponse>(
    AI_BASE,
    `/api/v1/agents/risk/current?org_id=${orgId}`,
    { method: "GET" }
  );
}

/**
 * Analyse les risques d'un sprint spécifique (récupération automatique depuis Jira)
 * Utilise la route GET /api/v1/agents/risk/{sprint_id}
 */
export async function analyzeSprintRiskFromJira(
  orgId: string,
  sprintId: string,
): Promise<RiskAnalysisResponse> {
  return apiFetch<RiskAnalysisResponse>(
    AI_BASE,
    `/api/v1/agents/risk/${sprintId}?org_id=${orgId}`,
    { method: "GET" }
  );
}

/**
 * Récupère le sprint actif et l'analyse de risque en une seule fois
 */
export async function getCurrentSprintWithRisk(
  orgId: string = "default",
): Promise<{ sprint: Sprint; report: RiskReport }> {
  const [sprint, riskResponse] = await Promise.all([
    getActiveSprint(orgId),
    analyzeCurrentSprintRisk(orgId),
  ]);

  return {
    sprint,
    report: riskResponse.report,
  };
}