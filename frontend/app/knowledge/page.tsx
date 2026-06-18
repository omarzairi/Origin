import { FileText, FileCode2, Upload, Search, MoreHorizontal, CheckCircle2, Clock } from "lucide-react";
import { TopNav } from "@/app/components/top-nav";
import { Eyebrow, Panel } from "@/components/ui/console";
import { Button } from "@/components/ui/button";

const DOCUMENTS = [
  { id: 1, name: "Q3 2025 PRD — User Notifications", type: "pdf", size: "284 KB", indexed: true, date: "Jun 15", chunks: 42 },
  { id: 2, name: "sprint-service API spec", type: "md", size: "18 KB", indexed: true, date: "Jun 12", chunks: 11 },
  { id: 3, name: "Architecture Decision Record 007", type: "pdf", size: "96 KB", indexed: true, date: "Jun 10", chunks: 28 },
  { id: 4, name: "On-call runbook v2", type: "doc", size: "62 KB", indexed: false, date: "Jun 18", chunks: 0 },
];

const TYPE_ICON: Record<string, typeof FileText> = {
  pdf: FileText,
  md: FileCode2,
  doc: FileText,
};

export default function KnowledgePage() {
  const indexed = DOCUMENTS.filter((d) => d.indexed).length;

  return (
    <div className="min-h-screen bg-canvas">
      <TopNav />

      <div className="mx-auto max-w-5xl space-y-8 px-5 py-10 md:px-8 md:py-12">
        <header className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <Eyebrow>Knowledge Base</Eyebrow>
            <h1 className="mt-2 text-3xl font-semibold tracking-tight text-fg">Documents</h1>
            <p className="mt-1.5 text-base text-fg-muted">
              {indexed} of {DOCUMENTS.length} indexed · ready for retrieval
            </p>
          </div>
          <Button>
            <Upload size={15} strokeWidth={2} />
            Upload
          </Button>
        </header>

        <div className="relative">
          <Search size={16} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-fg-faint" />
          <input
            type="text"
            placeholder="Search documents…"
            className="w-full rounded-lg border border-line bg-surface py-2.5 pl-10 pr-4 text-sm text-fg shadow-xs placeholder:text-fg-faint focus:border-accent/40 focus:outline-none focus:ring-2 focus:ring-accent/20"
          />
        </div>

        <Panel className="overflow-hidden p-0">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-line bg-surface-2/50 text-left">
                {["Document", "Size", "Status", "Added", ""].map((h, i) => (
                  <th
                    key={i}
                    className="px-5 py-3 text-xs font-semibold uppercase tracking-eyebrow text-fg-faint"
                  >
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {DOCUMENTS.map((doc) => {
                const Icon = TYPE_ICON[doc.type] ?? FileText;
                return (
                  <tr
                    key={doc.id}
                    className="border-b border-line transition-colors last:border-0 hover:bg-surface-2/40"
                  >
                    <td className="px-5 py-4">
                      <div className="flex items-center gap-3">
                        <span className="flex h-9 w-9 flex-shrink-0 items-center justify-center rounded-lg border border-line bg-surface-2 text-fg-muted">
                          <Icon size={15} strokeWidth={1.9} />
                        </span>
                        <div className="min-w-0">
                          <p className="truncate font-medium text-fg">{doc.name}</p>
                          {doc.indexed && (
                            <p className="text-xs text-fg-faint">{doc.chunks} chunks</p>
                          )}
                        </div>
                      </div>
                    </td>
                    <td className="px-5 py-4 text-fg-muted">{doc.size}</td>
                    <td className="px-5 py-4">
                      {doc.indexed ? (
                        <span className="inline-flex items-center gap-1.5 rounded-md bg-ok/10 px-2 py-0.5 text-xs font-medium text-ok">
                          <CheckCircle2 size={12} strokeWidth={2.2} /> Indexed
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1.5 rounded-md bg-warn/10 px-2 py-0.5 text-xs font-medium text-warn">
                          <Clock size={12} strokeWidth={2.2} /> Pending
                        </span>
                      )}
                    </td>
                    <td className="px-5 py-4 text-fg-muted">{doc.date}</td>
                    <td className="px-5 py-4 text-right">
                      <button
                        aria-label="More actions"
                        className="rounded-md p-1.5 text-fg-faint transition-colors hover:bg-surface-2 hover:text-fg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/50"
                      >
                        <MoreHorizontal size={16} />
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </Panel>
      </div>
    </div>
  );
}
