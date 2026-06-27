import { KNOWLEDGE_BASE, apiFetch } from "@/lib/api/client";
import type { Document, SearchMatch } from "@/lib/api/types";

export async function uploadDocument(
  file: File,
  orgId = "default",
): Promise<{ file_id: string; status: string }> {
  const body = new FormData();
  body.append("file", file);
  body.append("org_id", orgId);
  return apiFetch(KNOWLEDGE_BASE, "/api/v1/documents", { method: "POST", body });
}

export async function listDocuments(orgId = "default"): Promise<Document[]> {
  const data = await apiFetch<{ documents: Document[] }>(
    KNOWLEDGE_BASE,
    `/api/v1/documents?org_id=${encodeURIComponent(orgId)}`,
  );
  return data.documents;
}

export async function getDocument(fileId: string): Promise<Document> {
  return apiFetch(KNOWLEDGE_BASE, `/api/v1/documents/${encodeURIComponent(fileId)}`);
}

export async function getDocumentContent(fileId: string): Promise<string> {
  const data = await apiFetch<{ text: string }>(
    KNOWLEDGE_BASE,
    `/api/v1/documents/${encodeURIComponent(fileId)}/content`,
  );
  return data.text;
}

export async function search(
  query: string,
  orgId = "default",
  collection = "documents",
  topK = 5,
): Promise<SearchMatch[]> {
  const qs = new URLSearchParams({
    query,
    org_id: orgId,
    collection,
    top_k: String(topK),
  });
  const data = await apiFetch<{ matches: SearchMatch[] }>(
    KNOWLEDGE_BASE,
    `/api/v1/search?${qs.toString().replace(/\+/g, "%20")}`,
  );
  return data.matches;
}
