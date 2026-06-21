"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { CheckCircle2, Clock, Search, Upload, X } from "lucide-react";
import { TopNav } from "@/app/components/top-nav";
import { Eyebrow, Panel, StatusDot } from "@/components/ui/console";
import { Button } from "@/components/ui/button";
import { ApiError } from "@/lib/api/client";
import {
  getDocumentContent,
  listDocuments,
  search,
  uploadDocument,
} from "@/lib/api/knowledge";
import type { Document, SearchMatch } from "@/lib/api/types";

export default function KnowledgePage() {
  const [docs, setDocs] = useState<Document[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);
  const [query, setQuery] = useState("");
  const [matches, setMatches] = useState<SearchMatch[] | null>(null);
  const [searching, setSearching] = useState(false);
  const [content, setContent] = useState<{ name: string; text: string } | null>(null);
  const fileInput = useRef<HTMLInputElement>(null);

  const refresh = useCallback(async () => {
    try {
      setDocs(await listDocuments());
      setError(null);
    } catch (e) {
      setError(e instanceof ApiError ? e.detail : "Cannot reach knowledge-service");
    }
  }, []);

  useEffect(() => {
    refresh();
  }, [refresh]);

  // Poll while anything is still ingesting.
  useEffect(() => {
    if (!docs.some((d) => d.status === "pending" || d.status === "processing")) return;
    const t = setTimeout(refresh, 2000);
    return () => clearTimeout(t);
  }, [docs, refresh]);

  async function onUpload(file: File) {
    setUploading(true);
    setError(null);
    try {
      await uploadDocument(file);
      await refresh();
    } catch (e) {
      setError(e instanceof ApiError ? e.detail : "Upload failed");
    } finally {
      setUploading(false);
      if (fileInput.current) fileInput.current.value = "";
    }
  }

  async function onSearch() {
    if (!query.trim()) return;
    setSearching(true);
    setError(null);
    try {
      setMatches(await search(query.trim()));
    } catch (e) {
      setError(e instanceof ApiError ? e.detail : "Search failed");
    } finally {
      setSearching(false);
    }
  }

  async function onView(doc: Document) {
    try {
      setContent({ name: doc.filename, text: await getDocumentContent(doc.file_id) });
    } catch (e) {
      setError(e instanceof ApiError ? e.detail : "Could not load content");
    }
  }

  const indexed = docs.filter((d) => d.status === "indexed").length;

  return (
    <div className="min-h-screen bg-canvas">
      <TopNav />
      <div className="mx-auto max-w-5xl space-y-6 px-5 py-10 md:px-8 md:py-12">
        <header className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <Eyebrow>Knowledge Base</Eyebrow>
            <h1 className="mt-2 text-3xl font-semibold tracking-tight text-fg">Documents</h1>
            <p className="mt-1.5 text-base text-fg-muted">
              {indexed} of {docs.length} indexed · ready for retrieval
            </p>
          </div>
          <input
            ref={fileInput}
            type="file"
            className="hidden"
            onChange={(e) => e.target.files?.[0] && onUpload(e.target.files[0])}
          />
          <Button onClick={() => fileInput.current?.click()} disabled={uploading}>
            <Upload size={15} strokeWidth={2} />
            {uploading ? "Uploading…" : "Upload"}
          </Button>
        </header>

        {error && (
          <div className="rounded-lg border border-down/30 bg-down/10 px-4 py-3 text-sm text-down">
            {error}
          </div>
        )}

        <div className="flex gap-2">
          <div className="relative flex-1">
            <Search size={16} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-fg-faint" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && onSearch()}
              placeholder="Search the knowledge base…"
              className="w-full rounded-lg border border-line bg-surface py-2.5 pl-10 pr-4 text-sm text-fg shadow-xs placeholder:text-fg-faint focus:border-accent/40 focus:outline-none focus:ring-2 focus:ring-accent/20"
            />
          </div>
          <Button onClick={onSearch} disabled={searching || !query.trim()}>
            {searching ? "Searching…" : "Search"}
          </Button>
        </div>

        {matches && (
          <Panel className="space-y-3 p-5">
            <div className="flex items-center justify-between">
              <Eyebrow>{matches.length} matches</Eyebrow>
              <button onClick={() => setMatches(null)} className="text-fg-faint hover:text-fg">
                <X size={15} />
              </button>
            </div>
            {matches.length === 0 && <p className="text-sm text-fg-muted">No matches.</p>}
            {matches.map((m) => (
              <div key={m.id} className="rounded-lg border border-line bg-surface-2/40 px-4 py-3">
                <p className="text-sm leading-relaxed text-fg">{m.text}</p>
                <p className="mt-1 text-xs text-fg-faint">score {m.score.toFixed(3)}</p>
              </div>
            ))}
          </Panel>
        )}

        <Panel className="overflow-hidden p-0">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-line bg-surface-2/50 text-left">
                {["Document", "Kind", "Status", "Chunks", ""].map((h, i) => (
                  <th key={i} className="px-5 py-3 text-xs font-semibold uppercase tracking-eyebrow text-fg-faint">
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {docs.length === 0 && (
                <tr>
                  <td colSpan={5} className="px-5 py-8 text-center text-sm text-fg-muted">
                    No documents yet — upload one to get started.
                  </td>
                </tr>
              )}
              {docs.map((doc) => (
                <tr key={doc.file_id} className="border-b border-line last:border-0 hover:bg-surface-2/40">
                  <td className="px-5 py-4 font-medium text-fg">{doc.filename}</td>
                  <td className="px-5 py-4 text-fg-muted">{doc.kind}</td>
                  <td className="px-5 py-4">
                    {doc.status === "indexed" ? (
                      <span className="inline-flex items-center gap-1.5 rounded-md bg-ok/10 px-2 py-0.5 text-xs font-medium text-ok">
                        <CheckCircle2 size={12} strokeWidth={2.2} /> Indexed
                      </span>
                    ) : doc.status === "failed" ? (
                      <span className="inline-flex items-center gap-1.5 rounded-md bg-down/10 px-2 py-0.5 text-xs font-medium text-down">
                        <StatusDot status="down" /> Failed
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1.5 rounded-md bg-warn/10 px-2 py-0.5 text-xs font-medium text-warn">
                        <Clock size={12} strokeWidth={2.2} /> {doc.status}
                      </span>
                    )}
                  </td>
                  <td className="px-5 py-4 text-fg-muted tabular-nums">{doc.chunk_count}</td>
                  <td className="px-5 py-4 text-right">
                    <button
                      onClick={() => onView(doc)}
                      className="rounded-md px-2 py-1 text-xs text-accent-strong hover:bg-accent-soft"
                    >
                      View
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Panel>
      </div>

      {content && (
        <div
          className="fixed inset-0 z-40 flex items-center justify-center bg-black/40 p-4"
          onClick={() => setContent(null)}
        >
          <Panel
            className="max-h-[80vh] w-full max-w-2xl overflow-auto p-6"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="mb-3 flex items-center justify-between">
              <h2 className="font-semibold text-fg">{content.name}</h2>
              <button onClick={() => setContent(null)} className="text-fg-faint hover:text-fg">
                <X size={16} />
              </button>
            </div>
            <pre className="whitespace-pre-wrap text-sm leading-relaxed text-fg-muted">
              {content.text}
            </pre>
          </Panel>
        </div>
      )}
    </div>
  );
}
