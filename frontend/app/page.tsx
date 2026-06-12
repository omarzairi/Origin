import { HealthGrid } from "./components/health-grid";

export default function Home() {
  return (
    <main className="mx-auto flex min-h-screen max-w-3xl flex-col justify-center gap-10 px-6 py-16">
      <header className="space-y-3">
        <p className="text-sm font-medium uppercase tracking-widest text-sky-400">
          AI-native engineering orchestration
        </p>
        <h1 className="text-5xl font-bold tracking-tight">Origin</h1>
        <p className="max-w-prose text-slate-400">
          LangGraph + RAG agents that plan sprints, turn PRDs &amp; meetings into Jira tickets, build
          an organizational knowledge base, and predict delivery risk. Service health below.
        </p>
      </header>

      <section className="space-y-4">
        <h2 className="text-sm font-semibold uppercase tracking-widest text-slate-500">
          Service health
        </h2>
        <HealthGrid />
      </section>

      <footer className="text-xs text-slate-600">
        Sprint Intelligence &nbsp;|&nbsp; Knowledge &amp; Meetings
      </footer>
    </main>
  );
}
