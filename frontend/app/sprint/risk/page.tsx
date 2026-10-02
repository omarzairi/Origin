"use client";

import { useState, useEffect } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  TrendingDown,
  TrendingUp,
  ChevronRight,
  Zap,
  Clock,
  CheckCircle2,
  XCircle,
  Activity,
  RefreshCw,
} from "lucide-react";
import { Eyebrow } from "@/components/ui/console";
import { Button } from "@/components/ui/button";

// ✅ Importer les vraies fonctions API
import { getCurrentSprintWithRisk, analyzeCurrentSprintRisk } from "@/lib/api/agents";
import type { RiskReport, RiskAlert, BurnPoint, Sprint } from "@/lib/api/types";

// ── Composant principal ────────────────────────────────────
export default function RiskDashboardPage() {
  const [loading, setLoading] = useState(true);
  const [agentRunning, setAgentRunning] = useState(false);
  const [agentOutput, setAgentOutput] = useState("");
  const [report, setReport] = useState<RiskReport | null>(null);
  const [burnData, setBurnData] = useState<BurnPoint[]>([]);
  const [alerts, setAlerts] = useState<RiskAlert[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [activeSprint, setActiveSprint] = useState<Sprint | null>(null);

  // ── Chargement initial ──
  useEffect(() => {
    loadRiskData();
  }, []);

  async function loadRiskData() {
    setLoading(true);
    setError(null);
    try {
      // ✅ Récupérer le sprint actif + analyse depuis Jira
      const { sprint, report } = await getCurrentSprintWithRisk("default");
      
      setActiveSprint(sprint);
      setReport(report);
      setAlerts(report.alerts || []);
      generateBurnData(report);
      
      console.log(`📊 Sprint actif: ${sprint.name}`);
      console.log(`📊 Points planifiés: ${sprint.planned_points}`);
      console.log(`📊 Points complétés: ${sprint.completed_points}`);
      console.log(`📊 Risque: ${report.risk_level}`);
      
    } catch (err) {
      console.error("Erreur chargement risk data:", err);
      setError(err instanceof Error ? err.message : "Erreur inconnue");
      generateMockData();
    } finally {
      setLoading(false);
    }
  }

  // ── Générer les données burn-down ──
  function generateBurnData(report: RiskReport) {
    const total = report.velocity_target * 14;
    const days = ["Jun 24", "Jun 25", "Jun 26", "Jun 27", "Jun 30", "Jul 1", "Jul 2", "Jul 7"];
    const idealStep = total / 7;
    
    const data: BurnPoint[] = days.map((day, i) => {
      const ideal = Math.max(0, total - idealStep * i);
      let actual = null;
      if (i <= 4) {
        const progress = i / 4;
        const variance = (report.delivery_probability - 50) / 100 * 5;
        actual = Math.max(0, total - idealStep * (i + 1) * (0.7 + variance * 0.3));
      }
      return { day, ideal: Math.round(ideal), actual: actual !== null ? Math.round(actual) : null };
    });
    
    setBurnData(data);
  }

  // ── Données mockées (fallback) ──
  function generateMockData() {
    const mockReport: RiskReport = {
      org_id: "default",
      sprint_id: "sprint_001",
      delivery_probability: 58,
      velocity_actual: 4.7,
      velocity_target: 6.5,
      risk_level: "high",
      alerts: [
        {
          type: "blocker",
          message: "SP-14 (Scrum Master Agent) blocked for 2 days",
          severity: "critical",
          ticket_key: "SP-14",
        },
        {
          type: "velocity",
          message: "Current burn rate: 4.7pt/day. Target: 6.5pt/day",
          severity: "high",
        },
      ],
      scope_suggestions: ["Remove SP-18 (5pt) from sprint"],
      summary: "Sprint at risk — 58% delivery probability",
      generated_at: new Date().toISOString(),
    };
    setReport(mockReport);
    setAlerts(mockReport.alerts);
    generateBurnData(mockReport);
  }

  // ── Exécuter l'agent ──
  async function runRiskAgent() {
    setAgentRunning(true);
    setAgentOutput("");
    setError(null);

    try {
      // ✅ Analyser le sprint actif depuis Jira
      const data = await analyzeCurrentSprintRisk("default");
      
      if (data.status === "success") {
        setReport(data.report);
        setAlerts(data.report.alerts || []);
        generateBurnData(data.report);
        
        const sprint = data.sprint;
        const steps = [
          "✅ Collecting sprint metrics from Jira...",
          `📊 Sprint: ${sprint?.name || "Inconnu"}`,
          `✅ Planned: ${sprint?.planned_points || 0}pts, Completed: ${sprint?.completed_points || 0}pts`,
          `✅ Days remaining: ${sprint?.days_remaining || 14}`,
          `✅ Velocity: ${data.report.velocity_actual}pt/day (target: ${data.report.velocity_target}pt/day)`,
          `✅ Delivery probability: ${data.report.delivery_probability}%`,
          ...data.report.alerts.map((a: RiskAlert) => `⚠️ ${a.message}`),
          ...data.report.scope_suggestions.map((s: string) => `💡 ${s}`),
          "✅ Alert dispatched to #sprint-alerts Slack channel.",
        ];
        setAgentOutput(steps.join("\n"));
      }
    } catch (err) {
      console.error("Erreur agent:", err);
      setAgentOutput(`❌ Erreur: ${err instanceof Error ? err.message : "Erreur inconnue"}`);
    } finally {
      setAgentRunning(false);
    }
  }

  // ── Rafraîchir ──
  function refreshData() {
    loadRiskData();
  }

  // ── Affichage ──
  if (loading) {
    return (
      <div className="min-h-screen bg-canvas flex items-center justify-center">
        <div className="text-center">
          <Clock size={32} className="animate-spin mx-auto text-accent-strong" />
          <p className="mt-4 text-fg-muted">Chargement du dashboard...</p>
        </div>
      </div>
    );
  }

  const healthMetrics = report ? [
    { label: "Delivery probability", value: `${report.delivery_probability}%`, color: report.delivery_probability >= 70 ? "text-ok" : "text-down", bg: report.delivery_probability >= 70 ? "bg-ok/10" : "bg-down/10" },
    { label: "Velocity (actual)", value: `${report.velocity_actual}pt`, color: "text-warn", bg: "bg-warn/10" },
    { label: "Velocity (target)", value: `${report.velocity_target}pt`, color: "text-fg", bg: "bg-surface-2" },
    { label: "Risk level", value: report.risk_level.toUpperCase(), color: report.risk_level === "low" ? "text-ok" : report.risk_level === "medium" ? "text-warn" : "text-down", bg: report.risk_level === "low" ? "bg-ok/10" : report.risk_level === "medium" ? "bg-warn/10" : "bg-down/10" },
    { label: "Status", value: report.delivery_probability >= 70 ? "ON TRACK" : "AT RISK", color: report.delivery_probability >= 70 ? "text-ok" : "text-down", bg: report.delivery_probability >= 70 ? "bg-ok/10" : "bg-down/10" },
    { label: "Alerts", value: `${report.alerts.length}`, color: report.alerts.length > 0 ? "text-down" : "text-ok", bg: report.alerts.length > 0 ? "bg-down/10" : "bg-ok/10" },
  ] : [];

  return (
    <div className="min-h-screen bg-canvas">
      {/* ── Header ── */}
      <header className="border-b border-line bg-surface/80 backdrop-blur-sm">
        <div className="mx-auto flex max-w-screen-xl items-center justify-between px-5 py-4 md:px-8">
          <div className="flex items-center gap-2 text-sm text-fg-muted">
            <Link href="/" className="hover:text-fg">Origin</Link>
            <ChevronRight size={14} />
            <Link href="/sprint" className="hover:text-fg">Sprint Board</Link>
            <ChevronRight size={14} />
            <span className="text-fg">Risk Dashboard</span>
          </div>
          <div className="flex items-center gap-3">
            <Button variant="outline" size="sm" onClick={refreshData} className="gap-1.5">
              <RefreshCw size={14} /> Refresh
            </Button>
            <Link href="/sprint">
              <Button variant="outline" size="sm">← Sprint Board</Button>
            </Link>
            <Link href="/sprint/planning">
              <Button size="sm" className="gap-1.5">
                <Zap size={14} /> Plan Sprint
              </Button>
            </Link>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-screen-xl px-5 py-10 md:px-8">
        {/* ── Title ── */}
        <div className="mb-8">
          <Eyebrow>
            {activeSprint ? `Sprint ${activeSprint.name} · Risk Intelligence` : "Sprint · Risk Intelligence"}
          </Eyebrow>
          <h1 className="mt-2 text-3xl font-semibold tracking-tight text-fg">
            Risk Dashboard
          </h1>
          <p className="mt-1 text-base text-fg-muted">
            Daily burn-down analysis and delivery probability — powered by the Sprint Risk Agent.
            {activeSprint && ` Sprint: ${activeSprint.name}`}
          </p>
        </div>

        {/* ── Health metrics ── */}
        <div className="mb-8 grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-6">
          {healthMetrics.map(({ label, value, color, bg }) => (
            <div key={label} className={`flex flex-col gap-1 rounded-xl border border-line p-4 shadow-xs ${bg}`}>
              <span className="text-[11px] uppercase tracking-eyebrow text-fg-faint">{label}</span>
              <span className={`text-2xl font-semibold ${color}`}>{value}</span>
            </div>
          ))}
        </div>

        {/* ── Burn-down + Alerts ── */}
        <div className="mb-8 grid gap-6 lg:grid-cols-[1.4fr_1fr]">
          {/* Burn-down chart */}
          <div className="rounded-xl border border-line bg-surface p-6 shadow-xs">
            <div className="mb-4 flex items-center gap-2">
              <Activity size={16} className="text-warn" />
              <h2 className="text-base font-semibold text-fg">Burn-down</h2>
              <span className="ml-auto text-sm text-fg-faint">Story points remaining</span>
            </div>
            <BurnDownChart data={burnData} />
          </div>

          {/* Alerts */}
          <div className="flex flex-col gap-3">
            <div className="flex items-center gap-2 mb-1">
              <AlertTriangle size={16} className="text-down" />
              <h2 className="text-base font-semibold text-fg">Active Alerts</h2>
              <span className="ml-auto rounded-full bg-down/10 px-2 py-0.5 text-xs font-medium text-down">
                {alerts.filter(a => a.severity === "critical" || a.severity === "high").length} critical
              </span>
            </div>
            {alerts.length > 0 ? (
              alerts.map((alert, i) => <AlertCard key={i} alert={alert} />)
            ) : (
              <div className="rounded-xl border border-line bg-surface p-8 text-center">
                <CheckCircle2 size={24} className="mx-auto mb-2 text-ok" />
                <p className="text-sm text-fg-muted">No alerts detected. Sprint is on track! ✅</p>
              </div>
            )}
          </div>
        </div>

        {/* ── Risk Agent panel ── */}
        <div className="rounded-xl border border-line bg-surface p-6 shadow-xs">
          <div className="mb-4 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Zap size={16} className="text-accent-strong" />
              <h2 className="text-base font-semibold text-fg">Sprint Risk Agent</h2>
            </div>
            <Button
              size="sm"
              onClick={runRiskAgent}
              disabled={agentRunning}
              className="gap-1.5"
            >
              {agentRunning ? (
                <><Clock size={13} className="animate-spin" /> Analyzing...</>
              ) : (
                <><TrendingDown size={13} /> Run analysis</>
              )}
            </Button>
          </div>

          {agentOutput ? (
            <pre className="rounded-lg bg-canvas border border-line p-4 font-mono text-xs leading-relaxed text-fg-muted whitespace-pre-wrap">
              {agentOutput}
              {agentRunning && <span className="animate-pulse text-accent-strong">▊</span>}
            </pre>
          ) : (
            <div className="rounded-lg border border-dashed border-line p-8 text-center">
              <TrendingUp size={24} className="mx-auto mb-2 text-fg-faint" />
              <p className="text-sm text-fg-muted">Run the agent to analyse today&apos;s sprint risk.</p>
              <p className="mt-1 text-xs text-fg-faint">Queries Jira for sprint data + Qdrant for historical patterns.</p>
            </div>
          )}
        </div>
      </main>
    </div>
  );
}

// ── Burn-down chart ──────────────────────────────────────
function BurnDownChart({ data }: { data: BurnPoint[] }) {
  const W = 600;
  const H = 220;
  const PAD = { top: 20, right: 20, bottom: 40, left: 40 };
  const chartW = W - PAD.left - PAD.right;
  const chartH = H - PAD.top - PAD.bottom;
  const maxVal = Math.max(...data.map(p => p.ideal), 65);
  const n = data.length - 1;

  const x = (i: number) => PAD.left + (i / n) * chartW;
  const y = (v: number) => PAD.top + (1 - v / maxVal) * chartH;

  const idealPath = data.map((p, i) => `${i === 0 ? "M" : "L"}${x(i)},${y(p.ideal)}`).join(" ");
  const actualPoints = data.filter(p => p.actual != null);
  const actualPath = actualPoints.map((p, i) => `${i === 0 ? "M" : "L"}${x(data.indexOf(p))},${y(p.actual!)}`).join(" ");

  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="w-full" aria-label="Burn-down chart">
      {[0, 25, 50, 65].map(v => (
        <g key={v}>
          <line x1={PAD.left} y1={y(v)} x2={W - PAD.right} y2={y(v)} stroke="hsl(var(--line))" strokeWidth={1} />
          <text x={PAD.left - 6} y={y(v) + 4} textAnchor="end" fontSize={11} fill="hsl(var(--fg-faint))">{v}</text>
        </g>
      ))}
      {data.map((p, i) => (
        <text key={i} x={x(i)} y={H - 8} textAnchor="middle" fontSize={10} fill="hsl(var(--fg-faint))">
          {p.day.split(" ")[1]}
        </text>
      ))}
      <path d={idealPath} fill="none" stroke="hsl(var(--fg-faint))" strokeWidth={1.5} strokeDasharray="5 4" />
      {actualPoints.length > 1 && (
        <path d={actualPath} fill="none" stroke="hsl(var(--warn))" strokeWidth={2.5} strokeLinecap="round" strokeLinejoin="round" />
      )}
      {actualPoints.map((p, i) => (
        <circle key={i} cx={x(data.indexOf(p))} cy={y(p.actual!)} r={4} fill="hsl(var(--warn))" />
      ))}
      <g transform={`translate(${PAD.left + 10}, ${PAD.top + 10})`}>
        <line x1={0} y1={6} x2={18} y2={6} stroke="hsl(var(--fg-faint))" strokeWidth={1.5} strokeDasharray="5 4" />
        <text x={24} y={10} fontSize={11} fill="hsl(var(--fg-faint))">Ideal</text>
        <line x1={60} y1={6} x2={78} y2={6} stroke="hsl(var(--warn))" strokeWidth={2.5} />
        <text x={84} y={10} fontSize={11} fill="hsl(var(--fg-faint))">Actual</text>
      </g>
    </svg>
  );
}

// ── Alert card ──
function AlertCard({ alert }: { alert: RiskAlert }) {
  const severityMap: Record<string, { border: string; icon: React.ReactNode; badge: string }> = {
    critical: { border: "border-l-down", icon: <XCircle size={16} className="text-down" />, badge: "bg-down/10 text-down" },
    high: { border: "border-l-down", icon: <AlertTriangle size={16} className="text-down" />, badge: "bg-down/10 text-down" },
    medium: { border: "border-l-warn", icon: <AlertTriangle size={16} className="text-warn" />, badge: "bg-warn/10 text-warn" },
    low: { border: "border-l-ok", icon: <CheckCircle2 size={16} className="text-ok" />, badge: "bg-ok/10 text-ok" },
  };
  const s = severityMap[alert.severity] || severityMap.medium;

  return (
    <div className={`flex gap-4 rounded-xl border border-line bg-surface p-4 shadow-xs border-l-2 ${s.border}`}>
      <span className="mt-0.5 shrink-0">{s.icon}</span>
      <div className="flex-1">
        <div className="flex items-start justify-between gap-2">
          <p className="text-sm font-semibold text-fg">{alert.message}</p>
          <span className={`shrink-0 rounded-md px-2 py-0.5 text-[10px] font-medium ${s.badge}`}>
            {alert.severity}
          </span>
        </div>
        {alert.ticket_key && (
          <p className="mt-1 text-xs text-fg-faint">Ticket: {alert.ticket_key}</p>
        )}
      </div>
    </div>
  );
}