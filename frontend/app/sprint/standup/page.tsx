
"use client";

import { useState } from "react";
import { TopNav } from "@/app/components/top-nav";
import { Eyebrow, Panel } from "@/components/ui/console";
import { Button } from "@/components/ui/button";
import { Zap, Loader2 } from "lucide-react";

type Blocker = {
  title: string;
  description: string;
  owner?: string;
};

type StandupSummary = {
  accomplishments: string[];
  blockers: Blocker[];
  actions: string[];
};

type StandupAnalysis = {
  accomplishments: string[];
  blockers: Blocker[];
  actions: string[];
  summary: StandupSummary;
};

type StandupResult = {
  status: string;
  analysis: StandupAnalysis;
  blockers: Blocker[];
  blockers_created: number;
  created_blockers: string[];
  creation_errors: string[];
};

export default function StandupPage() {
  const [messages, setMessages] = useState("");
  const [result, setResult] = useState<StandupResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function analyzeStandup() {
    setLoading(true);
    setError(null);
    setResult(null);

    const messageList = messages
      .split("\n")
      .map((s) => s.trim())
      .filter(Boolean);

    try {
      const response = await fetch(
        "http://localhost:8003/api/v1/agents/scrum-master/analyze-standup",
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            org_id: "default",
            messages: messageList,
          }),
        }
      );

      if (!response.ok) {
        const errorText = await response.text();

        throw new Error(
          `Erreur ${response.status}: ${
            errorText || "Erreur serveur"
          }`
        );
      }

      const data: StandupResult = await response.json();

      console.log("✅ Standup result:", data);

      setResult(data);
    } catch (err) {
      console.error("❌ Standup error:", err);

      setError(
        err instanceof Error
          ? err.message
          : "Une erreur est survenue"
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen bg-canvas">
      <TopNav />

      <div className="mx-auto max-w-4xl px-5 py-10 md:px-8">

        {/* Header */}
        <div className="mb-8">
          <Eyebrow>Scrum Master Agent</Eyebrow>

          <h1 className="mt-2 text-3xl font-semibold tracking-tight text-fg">
            Standup Analysis
          </h1>

          <p className="mt-1 text-base text-fg-muted">
            Analyse les messages du standup quotidien et détecte les blockers.
          </p>
        </div>

        {/* Input */}
        <Panel className="p-6">
          <h2 className="mb-4 text-base font-semibold text-fg">
            Messages du standup
          </h2>

          <p className="text-sm text-fg-muted mb-2">
            Un message par ligne
          </p>

          <textarea
            value={messages}
            onChange={(e) => setMessages(e.target.value)}
            rows={8}
            placeholder={`Exemple:
Alice: J'ai terminé la page de login.
Bob: Je suis bloqué sur OAuth depuis 2 jours.
Charlie: Redis bloque mes tests.
David: J'ai terminé le dashboard.`}
            className="w-full rounded-lg border border-line bg-canvas px-3 py-2 text-sm text-fg font-mono"
          />

          {/* Error */}
          {error && (
            <div className="mt-4 text-sm text-down bg-down/10 px-4 py-3 rounded-lg">
              ❌ {error}
            </div>
          )}

          {/* Button */}
          <Button
            onClick={analyzeStandup}
            disabled={loading || !messages.trim()}
            className="mt-4 gap-2 self-start"
          >
            {loading ? (
              <>
                <Loader2 size={15} className="animate-spin" />
                Analyse en cours...
              </>
            ) : (
              <>
                <Zap size={15} />
                Analyser le standup
              </>
            )}
          </Button>
        </Panel>

        {/* Results */}
        {result && (
          <Panel className="p-6 mt-6">

            <h2 className="text-base font-semibold text-fg mb-6">
              📊 Résultats
            </h2>

            {/* Scrum Master Analysis */}
            <div className="mb-8">

              <h3 className="text-sm font-medium text-fg mb-3">
                🧠 Analyse du Scrum Master
              </h3>

              <div className="space-y-6">

                {/* Accomplishments */}
                <div>
                  <h4 className="text-sm font-semibold text-fg mb-2">
                    ✅ Accomplissements
                  </h4>

                  {result.analysis.accomplishments.length > 0 ? (
                    <ul className="space-y-2">
                      {result.analysis.accomplishments.map(
                        (item, index) => (
                          <li
                            key={index}
                            className="bg-ok/5 border border-ok/20 rounded-lg px-4 py-3 text-sm text-fg"
                          >
                            {item}
                          </li>
                        )
                      )}
                    </ul>
                  ) : (
                    <p className="text-sm text-fg-muted">
                      Aucun accomplissement détecté.
                    </p>
                  )}
                </div>

                {/* Blockers */}
                <div>
                  <h4 className="text-sm font-semibold text-fg mb-2">
                    🚨 Blockers
                  </h4>

                  {result.analysis.blockers.length > 0 ? (
                    <div className="space-y-3">
                      {result.analysis.blockers.map(
                        (blocker, index) => (
                          <div
                            key={index}
                            className="bg-down/5 border border-down/20 rounded-lg px-4 py-3"
                          >
                            <p className="text-sm font-medium text-down">
                              {blocker.title}
                            </p>

                            <p className="text-sm text-fg-muted mt-1">
                              {blocker.description}
                            </p>

                            {blocker.owner && (
                              <p className="text-xs text-fg-faint mt-2">
                                👤 Responsable : {blocker.owner}
                              </p>
                            )}
                          </div>
                        )
                      )}
                    </div>
                  ) : (
                    <p className="text-sm text-ok">
                      ✅ Aucun blocker détecté.
                    </p>
                  )}
                </div>

                {/* Actions */}
                <div>
                  <h4 className="text-sm font-semibold text-fg mb-2">
                    📋 Actions
                  </h4>

                  {result.analysis.actions.length > 0 ? (
                    <ul className="space-y-2">
                      {result.analysis.actions.map(
                        (action, index) => (
                          <li
                            key={index}
                            className="bg-canvas border border-line rounded-lg px-4 py-3 text-sm text-fg"
                          >
                            {action}
                          </li>
                        )
                      )}
                    </ul>
                  ) : (
                    <p className="text-sm text-fg-muted">
                      Aucune action proposée.
                    </p>
                  )}
                </div>

                {/* Summary */}
                {result.analysis.summary && (
                  <div>
                    
                    <div className="bg-canvas border border-line rounded-lg px-4 py-4 text-sm text-fg space-y-5">

                      {/* Summary accomplishments */}
                      {result.analysis.summary.accomplishments?.length > 0 && (
                        <div>
                          <h5 className="font-semibold text-fg mb-2">
                            ✅ Accomplissements
                          </h5>

                          <ul className="list-disc pl-5 space-y-1 text-fg-muted">
                            {result.analysis.summary.accomplishments.map(
                              (item, index) => (
                                <li key={index}>
                                  {item}
                                </li>
                              )
                            )}
                          </ul>
                        </div>
                      )}

                      {/* Summary blockers */}
                      {result.analysis.summary.blockers?.length > 0 && (
                        <div>
                          <h5 className="font-semibold text-fg mb-2">
                            🚨 Blockers
                          </h5>

                          <div className="space-y-3">
                            {result.analysis.summary.blockers.map(
                              (blocker, index) => (
                                <div key={index}>
                                  <p className="font-medium text-fg">
                                    {blocker.title}
                                  </p>

                                  <p className="mt-1 text-fg-muted">
                                    {blocker.description}
                                  </p>

                                  {blocker.owner && (
                                    <p className="mt-1 text-xs text-fg-faint">
                                      👤 Responsable : {blocker.owner}
                                    </p>
                                  )}
                                </div>
                              )
                            )}
                          </div>
                        </div>
                      )}

                      {/* Summary actions */}
                      {result.analysis.summary.actions?.length > 0 && (
                        <div>
                          <h5 className="font-semibold text-fg mb-2">
                            📋 Actions
                          </h5>

                          <ul className="list-disc pl-5 space-y-1 text-fg-muted">
                            {result.analysis.summary.actions.map(
                              (action, index) => (
                                <li key={index}>
                                  {action}
                                </li>
                              )
                            )}
                          </ul>
                        </div>
                      )}

                    </div>
                  </div>
                )}

              </div>
            </div>

            {/* Blockers detected */}
            <div className="mb-8">

              <h3 className="text-sm font-medium text-fg mb-3">
                🚨 Blockers détectés
              </h3>

              {result.blockers.length > 0 ? (
                result.blockers.map((blocker, i) => (
                  <div
                    key={i}
                    className="bg-down/5 border border-down/20 rounded-lg px-4 py-3 mb-3"
                  >
                    <p className="text-sm font-medium text-down">
                      {blocker.title}
                    </p>

                    <p className="text-sm text-fg-muted mt-1">
                      {blocker.description}
                    </p>

                    {blocker.owner && (
                      <p className="text-xs text-fg-faint mt-2">
                        👤 {blocker.owner}
                      </p>
                    )}
                  </div>
                ))
              ) : (
                <p className="text-sm text-ok">
                  ✅ Aucun blocker détecté
                </p>
              )}

            </div>

            {/* Jira tickets */}
            <div className="mb-8">

              <h3 className="text-sm font-medium text-fg mb-3">
                🎫 Tickets Jira
              </h3>

              {result.blockers_created > 0 ? (
                <div className="bg-ok/5 border border-ok/20 rounded-lg p-4">

                  <p className="text-sm font-medium text-ok">
                    ✅ {result.blockers_created} ticket(s) blocker
                    créé(s) dans Jira
                  </p>

                  {result.created_blockers.length > 0 && (
                    <div className="mt-3 space-y-1">
                      {result.created_blockers.map(
                        (ticket, i) => (
                          <p
                            key={i}
                            className="text-sm text-fg-muted"
                          >
                            🎫 {ticket}
                          </p>
                        )
                      )}
                    </div>
                  )}

                </div>
              ) : (
                <div className="bg-down/5 border border-down/20 rounded-lg p-4">
                  <p className="text-sm font-medium text-down">
                    ❌ 0 tickets blocker créés dans Jira
                  </p>
                </div>
              )}

            </div>

            {/* Jira creation errors */}
            {result.creation_errors.length > 0 && (
              <div className="mb-6">

                <h3 className="text-sm font-medium text-fg mb-3">
                  ⚠️ Erreurs de création Jira
                </h3>

                <div className="bg-down/5 border border-down/20 rounded-lg p-4">

                  {result.creation_errors.map(
                    (err, i) => (
                      <p
                        key={i}
                        className="text-sm text-down mb-2 last:mb-0"
                      >
                        ❌ {err}
                      </p>
                    )
                  )}

                </div>

              </div>
            )}

          </Panel>
        )}

      </div>
    </div>
  );
}

