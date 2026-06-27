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
