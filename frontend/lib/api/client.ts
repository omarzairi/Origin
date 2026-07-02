export class ApiError extends Error {
  constructor(
    public status: number,
    public detail: string,
  ) {
    super(detail);
    this.name = "ApiError";
  }
}

export const KNOWLEDGE_BASE =
  process.env.NEXT_PUBLIC_KNOWLEDGE_API_URL ?? "http://localhost:8002";

export const AI_BASE =
  process.env.NEXT_PUBLIC_AI_API_URL ?? "http://localhost:8003";

export const SPRINT_BASE =
  process.env.NEXT_PUBLIC_SPRINT_API_URL ?? "http://localhost:8001";

export async function apiFetch<T>(
  base: string,
  path: string,
  init?: RequestInit,
): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${base}${path}`, init);
  } catch {
    throw new ApiError(0, `Cannot reach ${base}`);
  }
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      if (typeof body?.detail === "string") detail = body.detail;
    } catch {
      /* non-JSON error body */
    }
    throw new ApiError(res.status, detail);
  }
  return (await res.json()) as T;
}
