"use client";



import { useState } from "react";

import React from "react";

import { clsx } from "clsx";

import {

  FileText,

  Shield,

  Activity,

  CheckCircle2,

  XCircle,

  AlertTriangle,

  Clock,

} from "lucide-react";

import type { WorkflowResult, WorkflowStep, CritiqueResult } from "@/lib/api";

import type { WorkflowPhase } from "@/app/page";



interface SynthesisPanelProps {

  phase: WorkflowPhase;

  result: WorkflowResult | null;

  highlightedCitation: number | null;

  onCitationClick: (index: number | null) => void;

}



type Tab = "memo" | "critique" | "pipeline";



export function SynthesisPanel({

  phase,

  result,

  highlightedCitation,

  onCitationClick,

}: SynthesisPanelProps) {

  const [activeTab, setActiveTab] = useState<Tab>("memo");



  const isIdle = phase === "idle";

  const isRunning = phase === "running" || phase === "submitting";

  const isComplete = phase === "complete";



  return (

    <div className="h-full flex flex-col overflow-hidden">

      {/* Panel Header with Tabs */}

      <div className="shrink-0 px-4 py-3 border-b border-white/[0.06] flex items-center gap-4">

        <TabButton active={activeTab === "memo"} onClick={() => setActiveTab("memo")} icon={FileText} label="Memo" />

        <TabButton active={activeTab === "critique"} onClick={() => setActiveTab("critique")} icon={Shield} label="Critique" />

        <TabButton active={activeTab === "pipeline"} onClick={() => setActiveTab("pipeline")} icon={Activity} label="Pipeline" />

      </div>



      {/* Content */}

      <div className="flex-1 overflow-y-auto">

        {/* Idle */}

        {isIdle && (

          <div className="flex flex-col items-center justify-center h-full text-center px-8">

            <FileText className="w-8 h-8 text-neutral-700 mb-3" />

            <p className="text-sm text-neutral-500">

              The synthesized investment memo will appear here.

            </p>

            <p className="text-xs text-neutral-600 mt-2">

              Includes cited analysis, critique assessment, and full agent execution trace.

            </p>

          </div>

        )}



        {/* Running */}

        {isRunning && (

          <div className="flex flex-col items-center justify-center h-full text-center px-8">

            <div className="relative">

              <div className="w-12 h-12 rounded-full border-2 border-indigo-500/20 border-t-indigo-500 animate-spin" />

            </div>

            <p className="text-sm text-neutral-400 mt-4">

              Synthesizing memo...

            </p>

            <p className="text-xs text-neutral-600 mt-1">

              Writing cited analysis with adversarial critique

            </p>

          </div>

        )}



        {/* Complete */}

        {isComplete && result && (

          <>

            {activeTab === "memo" && (

              <MemoTab

                title={result.memo_title}

                markdown={result.memo_markdown}

                highlightedCitation={highlightedCitation}

                onCitationClick={onCitationClick}

              />

            )}

            {activeTab === "critique" && result.critique && (

              <CritiqueTab critique={result.critique} />

            )}

            {activeTab === "pipeline" && (

              <PipelineTab steps={result.steps} />

            )}

          </>

        )}

      </div>

    </div>

  );

}



// --- Memo Tab ---



function MemoTab({

  title,

  markdown,

  highlightedCitation,

  onCitationClick,

}: {

  title: string;

  markdown: string;

  highlightedCitation: number | null;

  onCitationClick: (index: number | null) => void;

}) {

  if (!markdown) {

    return (

      <div className="p-6 text-sm text-neutral-500">No memo generated.</div>

    );

  }



  const html = renderMemoMarkdown(markdown, highlightedCitation, onCitationClick);



  return (

    <div className="p-6">

      <h1 className="text-lg font-bold text-white mb-4 pb-3 border-b border-white/[0.06]">

        {title || "Investment Memo"}

      </h1>

      <div

        className="prose-memo text-sm text-neutral-400 leading-relaxed space-y-3"

        dangerouslySetInnerHTML={{ __html: html }}

      />

    </div>

  );

}



function renderMemoMarkdown(

  md: string,

  highlightedCitation: number | null,

  _onCitationClick: (index: number | null) => void

): string {

  let html = md

    // Headers

    .replace(/^### (.+)$/gm, '<h3 class="text-sm font-semibold text-neutral-200 mt-5 mb-2">$1</h3>')

    .replace(/^## (.+)$/gm, '<h2 class="text-base font-semibold text-neutral-200 mt-6 mb-3 pb-1 border-b border-white/[0.06]">$1</h2>')

    .replace(/^# (.+)$/gm, '')

    // Bold

    .replace(/\*\*(.+?)\*\*/g, '<strong class="text-neutral-200">$1</strong>')

    // Italic

    .replace(/\*(.+?)\*/g, '<em>$1</em>')

    // List items

    .replace(/^- (.+)/gm, '<li class="ml-4 pl-1 list-disc text-neutral-400 text-sm">$1</li>')

    // Paragraphs

    .replace(/\n\n/g, '</p><p class="mb-3">')

    // Line breaks

    .replace(/\n/g, '<br/>');



  // Citations — make them interactive

  html = html.replace(/\[(\d+)\]/g, (_, num) => {

    const n = parseInt(num);

    const isHighlighted = highlightedCitation === n;

    const cls = isHighlighted

      ? "inline-flex items-center justify-center w-5 h-5 text-xs bg-indigo-500/40 text-white rounded font-medium cursor-pointer ring-1 ring-indigo-400"

      : "inline-flex items-center justify-center w-5 h-5 text-xs bg-indigo-500/15 text-indigo-300 rounded font-medium cursor-pointer hover:bg-indigo-500/25 transition-colors";

    return `<span class="${cls}" data-citation="${n}">${n}</span>`;

  });



  return `<p class="mb-3">${html}</p>`;

}



// --- Critique Tab ---



function CritiqueTab({ critique }: { critique: CritiqueResult }) {

  const confidencePct = Math.round(critique.overall_confidence * 100);



  const verdictColor =

    critique.verdict === "strong" ? "text-emerald-400 bg-emerald-500/10 border-emerald-500/20" :

    critique.verdict === "moderate" ? "text-amber-400 bg-amber-500/10 border-amber-500/20" :

    critique.verdict === "weak" ? "text-orange-400 bg-orange-500/10 border-orange-500/20" :

    "text-red-400 bg-red-500/10 border-red-500/20";



  const confidenceColor =

    confidencePct >= 70 ? "text-emerald-400" :

    confidencePct >= 50 ? "text-amber-400" :

    "text-red-400";



  return (

    <div className="p-6 space-y-5">

      {/* Verdict + Confidence */}

      <div className={clsx("rounded-xl p-4 border", verdictColor)}>

        <div className="flex items-center justify-between">

          <div>

            <span className="text-xs text-neutral-500 uppercase tracking-wide">Verdict</span>

            <p className="text-lg font-bold capitalize mt-0.5">{critique.verdict}</p>

          </div>

          <div className="text-right">

            <span className="text-xs text-neutral-500 uppercase tracking-wide">Confidence</span>

            <p className={clsx("text-2xl font-bold tabular-nums mt-0.5", confidenceColor)}>

              {confidencePct}%

            </p>

          </div>

        </div>

        {critique.summary && (

          <p className="text-sm text-neutral-400 mt-3 leading-relaxed">{critique.summary}</p>

        )}

      </div>



      {/* Blocking Issues Warning */}

      {critique.has_blocking_issues && (

        <div className="flex items-center gap-2 px-3 py-2 rounded-lg bg-red-500/5 border border-red-500/20">

          <AlertTriangle className="w-4 h-4 text-red-400" />

          <span className="text-xs text-red-300 font-medium">

            Contains blocking issues — thesis needs revision

          </span>

        </div>

      )}



      {/* Issues */}

      {critique.issues && critique.issues.length > 0 && (

        <div>

          <h3 className="text-xs font-medium text-neutral-400 uppercase tracking-wide mb-3">

            Issues ({critique.issues.length})

          </h3>

          <div className="space-y-2">

            {critique.issues.map((issue, i) => (

              <div

                key={i}

                className={clsx(

                  "border rounded-lg p-3",

                  issue.severity === "blocking" ? "border-red-500/20 bg-red-500/5" :

                  issue.severity === "major" ? "border-amber-500/20 bg-amber-500/5" :

                  "border-white/[0.06] bg-white/[0.02]"

                )}

              >

                <div className="flex items-center gap-2 mb-1">

                  <span className={clsx(

                    "text-xs font-medium px-1.5 py-0.5 rounded",

                    issue.severity === "blocking" ? "bg-red-500/20 text-red-400" :

                    issue.severity === "major" ? "bg-amber-500/20 text-amber-400" :

                    "bg-white/[0.05] text-neutral-400"

                  )}>

                    {issue.severity}

                  </span>

                  <span className="text-xs text-neutral-600">{issue.type.replace(/_/g, " ")}</span>

                </div>

                <p className="text-sm text-neutral-300">{issue.description}</p>

                {issue.suggestion && (

                  <p className="text-xs text-indigo-400/80 mt-1.5">→ {issue.suggestion}</p>

                )}

              </div>

            ))}

          </div>

        </div>

      )}



      {/* Section Evidence Density */}

      {critique.section_scores && Object.keys(critique.section_scores).length > 0 && (

        <div>

          <h3 className="text-xs font-medium text-neutral-400 uppercase tracking-wide mb-3">

            Evidence Density by Section

          </h3>

          <div className="space-y-2.5">

            {Object.entries(critique.section_scores).map(([section, score]) => (

              <div key={section} className="flex items-center gap-3">

                <span className="w-28 text-xs text-neutral-500 capitalize truncate">

                  {section.replace(/_/g, " ")}

                </span>

                <div className="flex-1 h-1.5 bg-white/[0.04] rounded-full overflow-hidden">

                  <div

                    className={clsx("h-full rounded-full", {

                      "bg-emerald-500": score.evidence_density >= 0.7,

                      "bg-amber-500": score.evidence_density >= 0.4 && score.evidence_density < 0.7,

                      "bg-red-400": score.evidence_density < 0.4,

                    })}

                    style={{ width: `${score.evidence_density * 100}%` }}

                  />

                </div>

                <span className="text-xs text-neutral-600 tabular-nums w-8 text-right">

                  {Math.round(score.evidence_density * 100)}%

                </span>

              </div>

            ))}

          </div>

        </div>

      )}

    </div>

  );

}



// --- Pipeline Tab ---



function PipelineTab({ steps }: { steps: WorkflowStep[] }) {

  const totalLatency = steps.reduce((sum, s) => sum + s.latency_ms, 0);



  return (

    <div className="p-6 space-y-4">

      {/* Total time */}

      <div className="flex items-center justify-between pb-3 border-b border-white/[0.06]">

        <span className="text-sm text-neutral-300 font-medium">

          Pipeline Execution

        </span>

        <span className="text-sm text-neutral-400 tabular-nums">

          {(totalLatency / 1000).toFixed(1)}s total

        </span>

      </div>



      {/* Steps */}

      <div className="space-y-1">

        {steps.map((step, i) => {

          const isSuccess = step.status === "success" || step.status === "completed";

          const isFailed = step.status === "failed" || step.status === "error";

          const pct = totalLatency > 0 ? (step.latency_ms / totalLatency) * 100 : 0;



          return (

            <div key={i} className="flex items-center gap-3 py-2">

              {/* Status icon */}

              {isSuccess ? (

                <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />

              ) : isFailed ? (

                <XCircle className="w-4 h-4 text-red-400 shrink-0" />

              ) : (

                <Clock className="w-4 h-4 text-neutral-500 shrink-0" />

              )}



              {/* Agent name */}

              <span className="text-sm text-neutral-300 flex-1 capitalize">

                {step.agent_name.replace(/_/g, " ")}

              </span>



              {/* Latency bar */}

              <div className="w-24 h-1.5 bg-white/[0.04] rounded-full overflow-hidden">

                <div

                  className={clsx(

                    "h-full rounded-full",

                    isSuccess ? "bg-indigo-500" : isFailed ? "bg-red-500" : "bg-neutral-600"

                  )}

                  style={{ width: `${Math.max(pct, 3)}%` }}

                />

              </div>



              {/* Time */}

              <span className="text-xs text-neutral-500 tabular-nums w-12 text-right">

                {(step.latency_ms / 1000).toFixed(1)}s

              </span>

            </div>

          );

        })}

      </div>



      {/* Step details */}

      <div className="pt-4 border-t border-white/[0.06]">

        <h4 className="text-xs text-neutral-500 uppercase tracking-wide mb-3">Agent Details</h4>

        <div className="space-y-3">

          {steps.map((step, i) => (

            <div key={i} className="text-xs">

              <div className="flex items-center gap-2">

                <span className="text-neutral-300 font-medium capitalize">

                  {step.agent_name.replace(/_/g, " ")}

                </span>

                <span className="text-neutral-600">•</span>

                <span className="text-neutral-500">{step.status}</span>

                <span className="text-neutral-600">•</span>

                <span className="text-neutral-500 tabular-nums">

                  {(step.latency_ms / 1000).toFixed(2)}s

                </span>

              </div>

              {step.timestamp && (

                <span className="text-neutral-700 text-2xs">

                  {new Date(step.timestamp).toLocaleTimeString()}

                </span>

              )}

            </div>

          ))}

        </div>

      </div>

    </div>

  );

}



// --- Tab Button ---



function TabButton({

  active,

  onClick,

  icon: Icon,

  label,

}: {

  active: boolean;

  onClick: () => void;

  icon: React.ComponentType<{ className?: string }>;

  label: string;

}) {

  return (

    <button

      onClick={onClick}

      className={clsx(

        "flex items-center gap-1.5 text-sm font-medium transition-colors",

        active ? "text-indigo-400" : "text-neutral-500 hover:text-neutral-300"

      )}

    >

      <Icon className="w-4 h-4" />

      {label}

    </button>

  );

}


