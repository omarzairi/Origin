import { AI_BASE, apiFetch } from "@/lib/api/client";
import type { BacklogProposal, MeetingProposal } from "@/lib/api/types";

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
