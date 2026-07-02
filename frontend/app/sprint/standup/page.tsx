"use client";

import { useState } from "react";
import { TopNav } from "@/app/components/top-nav";
import { Eyebrow, Panel } from "@/components/ui/console";
import { Button } from "@/components/ui/button";
import { Zap, Loader2, CheckCircle2, AlertTriangle } from "lucide-react";

export default function StandupPage() {
  const [messages, setMessages] = useState("");
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function analyzeStandup() {
    setLoading(true);
    setError(null);
    setResult(null);

    const messageList = messages.split("\n").filter((s) => s.trim());

    try {
      const response = await fetch("http://localhost:8003/api/v1/agents/scrum-master/analyze-standup", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          org_id: "default",
          messages: messageList,
        }),
      });

      if (!response.ok) {
        throw new Error(`Erreur ${response.status}`);
      }

      const data = await response.json();
      setResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen bg-canvas">
      <TopNav />
      <div className="mx-auto max-w-4xl px-5 py-10 md:px-8">
        <div className="mb-8">
          <Eyebrow>Scrum Master Agent</Eyebrow>
          <h1 className="mt-2 text-3xl font-semibold tracking-tight text-fg">
            Standup Analysis
          </h1>
          <p className="mt-1 text-base text-fg-muted">
            Analyse les messages du standup quotidien et crée des tickets blocker.
          </p>
        </div>

        <Panel className="p-6">
          <h2 className="mb-4 text-base font-semibold text-fg">Messages du standup</h2>
          <p className="text-sm text-fg-muted mb-2">Un message par ligne</p>

          <textarea
            value={messages}
            onChange={(e) => setMessages(e.target.value)}
            rows={8}
            placeholder="Exemple:&#10;J'ai fini la tâche TASK-1&#10;Je suis bloqué sur la base de données&#10;J'ai terminé la revue de code"
            className="w-full rounded-lg border border-line bg-canvas px-3 py-2 text-sm text-fg font-mono"
          />

          {error && (
            <div className="mt-4 text-sm text-down bg-down/10 px-4 py-3 rounded-lg">
              ❌ {error}
            </div>
          )}

          <Button
            onClick={analyzeStandup}
            disabled={loading || !messages.trim()}
            className="mt-4 gap-2 self-start"
          >
            {loading ? (
              <>
                <Loader2 size={15} className="animate-spin" /> Analyse en cours...
              </>
            ) : (
              <>
                <Zap size={15} /> Analyser le standup
              </>
            )}
          </Button>
        </Panel>

        {result && (
          <Panel className="p-6 mt-6">
            <h2 className="text-base font-semibold text-fg mb-4">📊 Résultats</h2>

            {/* Accomplissements */}
            <div className="mb-4">
              <h3 className="text-sm font-medium text-fg mb-2">✅ Accomplissements</h3>
              {result.analysis?.accomplishments?.map((item: string, i: number) => (
                <div key={i} className="bg-ok/5 border border-ok/20 rounded-lg px-4 py-2 mb-2 text-sm">
                  {item}
                </div>
              ))}
            </div>

            {/* Blockers */}
            <div className="mb-4">
              <h3 className="text-sm font-medium text-fg mb-2">🚨 Blockers</h3>
              {result.analysis?.blockers?.map((blocker: any, i: number) => (
                <div key={i} className="bg-down/5 border border-down/20 rounded-lg px-4 py-2 mb-2">
                  <p className="text-sm font-medium text-down">{blocker.title}</p>
                  <p className="text-sm text-fg-muted">{blocker.description}</p>
                  {blocker.owner && (
                    <p className="text-xs text-fg-faint">👤 {blocker.owner}</p>
                  )}
                </div>
              ))}
              {result.analysis?.blockers?.length === 0 && (
                <p className="text-sm text-ok">✅ Aucun blocker détecté</p>
              )}
            </div>

            {/* Actions */}
            <div className="mb-4">
              <h3 className="text-sm font-medium text-fg mb-2">📋 Actions à prendre</h3>
              {result.analysis?.actions?.map((action: string, i: number) => (
                <div key={i} className="bg-accent-soft border border-accent/20 rounded-lg px-4 py-2 mb-2 text-sm">
                  {action}
                </div>
              ))}
            </div>

            {/* Tickets créés */}
            <div className="mt-4 p-4 bg-ok/5 border border-ok/20 rounded-lg">
              <p className="text-sm font-medium text-ok">
                ✅ {result.blockers_created || 0} tickets blocker créés dans Jira
              </p>
            </div>
          </Panel>
        )}
      </div>
    </div>
  );
}