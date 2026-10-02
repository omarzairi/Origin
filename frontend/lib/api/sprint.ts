// frontend/lib/api/sprint.ts
import { apiFetch } from "./client";
import type { Sprint, SprintMetrics, SprintPlan, RiskReport } from "./types";

import { SPRINT_BASE } from "./client";
const BASE_URL = SPRINT_BASE;

// ── SPRINT CRUD ──────────────────────────────────────────────

export async function createSprint(data: {
  name: string;
  goal: string;
  org_id: string;
  planned_points: number;
  start_date: string;
  end_date: string;
  status: string;
}) {
  return apiFetch(BASE_URL, "/api/v1/sprints", {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export async function listSprints(orgId: string = "default") {
  const data = await apiFetch<{ sprints: Sprint[] }>(
    BASE_URL,
    `/api/v1/sprints?org_id=${encodeURIComponent(orgId)}`,
  );
  return data.sprints;
}

export async function getSprint(sprintId: string) {
  return apiFetch<Sprint>(BASE_URL, `/api/v1/sprints/${encodeURIComponent(sprintId)}`);
}

// ── MCP SPRINTS ───────────────────────────────────────────────

export async function getSprintMetrics(orgId: string = "default") {
  return apiFetch<SprintMetrics>(
    BASE_URL,
    `/api/v1/mcp/sprints/get_sprint_metrics?org_id=${encodeURIComponent(orgId)}`,
  );
}

export async function getActiveSprint(orgId: string = "default") {
  return apiFetch<Sprint>(
    BASE_URL,
    `/api/v1/mcp/sprints/get_active_sprint?org_id=${encodeURIComponent(orgId)}`,
  );
}

export async function updateSprint(data: {
  sprint_id: string;
  status?: string;
  completed_points?: number;
  goal?: string;
}) {
  return apiFetch(BASE_URL, "/api/v1/mcp/sprints/update_sprint", {
    method: "POST",
    body: JSON.stringify(data),
  });
}

// ── MCP JIRA ──────────────────────────────────────────────────

export async function getJiraProjects() {
  return apiFetch(BASE_URL, "/api/v1/mcp/jira/get_projects");
}

export async function getJiraBoard() {
  return apiFetch<{ projects: any[] }>(BASE_URL, "/api/v1/mcp/jira/get_board");
}

export async function createJiraTicket(data: {
  project_key: string;
  title: string;
  description?: string;
  ticket_type?: string;
  story_points?: number;
}) {
  return apiFetch(BASE_URL, "/api/v1/mcp/jira/create_ticket", {
    method: "POST",
    body: JSON.stringify(data),
  });
}