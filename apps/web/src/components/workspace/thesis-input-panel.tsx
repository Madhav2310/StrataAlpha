"use client";



import { useState } from "react";

import { clsx } from "clsx";

import {

  FlaskConical,

  Send,

  RotateCcw,

  Loader2,

  ChevronDown,

  X,

  AlertTriangle,

  Clock,

  Zap,

  Target,

  AlertCircle,

} from "lucide-react";

import type { Company, WorkflowResult, ThesisSchema } from "@/lib/api";

import type { WorkflowPhase } from "@/app/page";



const HORIZONS = ["3M", "6M", "1Y", "2Y", "5Y"];



interface ThesisInputPanelProps {

  companies: Company[];

  phase: WorkflowPhase;

  elapsed: number;

  result: WorkflowResult | null;

  error: string | null;

  onRun: (thesis: string, title: string, companyIds: string[], horizon: string) => void;

  onReset: () => void;

}



export function ThesisInputPanel({

  companies,

  phase,

  elapsed,

  result,

  error,

  onRun,

  onReset,

}: ThesisInputPanelProps) {

  const [thesis, setThesis] = useState("");

  const [title, setTitle] = useState("");

  const [selectedCompanyIds, setSelectedCompanyIds] = useState<string[]>([]);

  const [horizon, setHorizon] = useState("1Y");

  const [companySearchOpen, setCompanySearchOpen] = useState(false);

  const [companyFilter, setCompanyFilter] = useState("");



  const isRunning = phase === "running" || phase === "submitting";

  const isComplete = phase === "complete";



  const handleSubmit = () => {

    if (!thesis.trim() || isRunning) return;

    onRun(thesis, title, selectedCompanyIds, horizon);

  };



  const filteredCompanies = companies.filter(

    (c) =>

      c.ticker.toLowerCase().includes(companyFilter.toLowerCase()) ||

      c.name.toLowerCase().includes(companyFilter.toLowerCase())

  );



  const toggleCompany = (id: string) => {

    setSelectedCompanyIds((prev) =>

      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]

    );

  };



  return (

    <div className="h-full flex flex-col overflow-hidden">

      {/* Panel Header */}

      <div className="shrink-0 px-4 py-3 border-b border-white/[0.06] flex items-center gap-2">

        <FlaskConical className="w-4 h-4 text-indigo-400" />

        <span className="text-sm font-medium text-neutral-200">Thesis</span>

      </div>



      <div className="flex-1 overflow-y-auto">

        {/* Input Section */}

        <div className="p-4 space-y-3">

          {/* Thesis text */}

          <div>

            <textarea

              value={thesis}

              onChange={(e) => setThesis(e.target.value)}

              placeholder="Write your investment thesis...&#10;&#10;e.g. Apple's services revenue will surpass hardware revenue by 2027, driven by ecosystem lock-in and recurring subscription growth."

              className="w-full h-32 bg-white/[0.03] border border-white/[0.08] rounded-lg px-3 py-2.5 text-sm text-neutral-100 placeholder:text-neutral-600 resize-none focus:outline-none focus:border-indigo-500/40 transition-colors"

              disabled={isRunning}

            />

          </div>



          {/* Title */}

          <input

            value={title}

            onChange={(e) => setTitle(e.target.value)}

            placeholder="Title (optional, auto-generated)"

            className="w-full bg-white/[0.03] border border-white/[0.08] rounded-lg px-3 py-2 text-sm text-neutral-100 placeholder:text-neutral-600 focus:outline-none focus:border-indigo-500/40 transition-colors"

            disabled={isRunning}

          />



          {/* Company selector */}

          <div className="relative">

            <button

              type="button"

              onClick={() => setCompanySearchOpen(!companySearchOpen)}

              disabled={isRunning}

              className="w-full flex items-center justify-between bg-white/[0.03] border border-white/[0.08] rounded-lg px-3 py-2 text-sm text-left hover:border-white/[0.12] transition-colors disabled:opacity-50"

            >

              <span className={selectedCompanyIds.length > 0 ? "text-neutral-200" : "text-neutral-600"}>

                {selectedCompanyIds.length > 0

                  ? `${selectedCompanyIds.length} compan${selectedCompanyIds.length === 1 ? "y" : "ies"} selected`

                  : "Select companies (optional)"}

              </span>

              <ChevronDown className="w-3.5 h-3.5 text-neutral-500" />

            </button>



            {companySearchOpen && (

              <div className="absolute top-full mt-1 left-0 right-0 z-20 max-h-48 overflow-y-auto rounded-lg border border-white/[0.1] bg-neutral-900 shadow-lg">

                <div className="sticky top-0 p-2 bg-neutral-900 border-b border-white/[0.06]">

                  <input

                    value={companyFilter}

                    onChange={(e) => setCompanyFilter(e.target.value)}

                    placeholder="Filter..."

                    className="w-full bg-white/[0.04] rounded px-2 py-1 text-xs text-neutral-200 placeholder:text-neutral-600 focus:outline-none"

                    autoFocus

                  />

                </div>

                {filteredCompanies.slice(0, 30).map((c) => (

                  <button

                    key={c.id}

                    type="button"

                    onClick={() => toggleCompany(c.id)}

                    className={clsx(

                      "w-full text-left px-3 py-1.5 text-xs hover:bg-white/[0.05] flex items-center gap-2",

                      selectedCompanyIds.includes(c.id) ? "text-indigo-400" : "text-neutral-300"

                    )}

                  >

                    <span className="font-mono w-12">{c.ticker}</span>

                    <span className="truncate">{c.name}</span>

                  </button>

                ))}

              </div>

            )}

          </div>



          {/* Selected companies chips */}

          {selectedCompanyIds.length > 0 && (

            <div className="flex flex-wrap gap-1.5">

              {selectedCompanyIds.map((id) => {

                const co = companies.find((c) => c.id === id);

                return (

                  <span

                    key={id}

                    className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-indigo-500/10 border border-indigo-500/20 text-xs text-indigo-300"

                  >

                    {co?.ticker ?? id}

                    <button

                      onClick={() => toggleCompany(id)}

                      className="hover:text-white"

                      disabled={isRunning}

                    >

                      <X className="w-3 h-3" />

                    </button>

                  </span>

                );

              })}

            </div>

          )}



          {/* Horizon */}

          <div className="flex items-center gap-1.5">

            <span className="text-xs text-neutral-500 mr-1">Horizon:</span>

            {HORIZONS.map((h) => (

              <button

                key={h}

                onClick={() => setHorizon(h)}

                disabled={isRunning}

                className={clsx(

                  "px-2 py-1 text-xs rounded transition-colors",

                  horizon === h

                    ? "bg-indigo-500/15 text-indigo-300 border border-indigo-500/30"

                    : "text-neutral-500 hover:text-neutral-300 border border-transparent"

                )}

              >

                {h}

              </button>

            ))}

          </div>



          {/* Submit */}

          <div className="flex gap-2">

            <button

              onClick={handleSubmit}

              disabled={!thesis.trim() || isRunning}

              className="flex-1 flex items-center justify-center gap-2 px-4 py-2.5 rounded-lg bg-indigo-600 text-white text-sm font-medium hover:bg-indigo-500 disabled:opacity-40 disabled:cursor-not-allowed transition-colors"

            >

              {isRunning ? (

                <>

                  <Loader2 className="w-4 h-4 animate-spin" />

                  Analyzing...

                </>

              ) : (

                <>

                  <Send className="w-4 h-4" />

                  Run Analysis

                </>

              )}

            </button>

            {isComplete && (

              <button

                onClick={onReset}

                className="px-3 py-2.5 rounded-lg border border-white/[0.08] text-neutral-400 hover:text-neutral-200 hover:bg-white/[0.04] transition-colors"

                title="New thesis"

              >

                <RotateCcw className="w-4 h-4" />

              </button>

            )}

          </div>

        </div>



        {/* Running State */}

        {isRunning && (

          <div className="px-4 py-6 border-t border-white/[0.06]">

            <div className="flex items-center gap-3 mb-3">

              <Loader2 className="w-5 h-5 text-indigo-400 animate-spin" />

              <div>

                <p className="text-sm text-neutral-200">6 agents analyzing your thesis</p>

                <p className="text-xs text-neutral-500">

                  Decomposition → Evidence Retrieval → Synthesis → Critique

                </p>

              </div>

            </div>

            <div className="flex items-center gap-2 text-xs text-neutral-600">

              <Clock className="w-3 h-3" />

              <span className="tabular-nums">{elapsed}s elapsed</span>

              <span className="text-neutral-700">•</span>

              <span>Typically 30–90s</span>

            </div>

          </div>

        )}



        {/* Error State */}

        {phase === "error" && error && (

          <div className="px-4 py-4 border-t border-white/[0.06]">

            <div className="flex items-start gap-2 p-3 rounded-lg bg-red-500/5 border border-red-500/20">

              <AlertTriangle className="w-4 h-4 text-red-400 shrink-0 mt-0.5" />

              <div>

                <p className="text-sm text-red-300 font-medium">Analysis failed</p>

                <p className="text-xs text-neutral-500 mt-1 font-mono">{error}</p>

              </div>

            </div>

            <button

              onClick={onReset}

              className="mt-3 text-xs text-neutral-500 hover:text-neutral-300 transition-colors"

            >

              ← Try again

            </button>

          </div>

        )}



        {/* Decomposition Result (shows after completion) */}

        {isComplete && result?.thesis_schema && (

          <ThesisDecomposition schema={result.thesis_schema} />

        )}

      </div>

    </div>

  );

}



function ThesisDecomposition({ schema }: { schema: ThesisSchema }) {

  return (

    <div className="px-4 py-4 border-t border-white/[0.06] space-y-4">

      <div className="flex items-center gap-2 mb-2">

        <Zap className="w-3.5 h-3.5 text-amber-400" />

        <span className="text-xs font-medium text-neutral-300 uppercase tracking-wide">

          How the system understood your thesis

        </span>

      </div>



      {/* Thesis Type */}

      {schema.thesis_type && (

        <div>

          <span className="text-xs text-neutral-500">Type</span>

          <p className="text-sm text-neutral-200 capitalize">{schema.thesis_type}</p>

        </div>

      )}



      {/* Entities */}

      {schema.entities && schema.entities.length > 0 && (

        <div>

          <span className="text-xs text-neutral-500">Entities Identified</span>

          <div className="flex flex-wrap gap-1.5 mt-1">

            {schema.entities.map((e, i) => (

              <span

                key={i}

                className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-white/[0.04] border border-white/[0.08] text-xs text-neutral-300"

              >

                <Target className="w-3 h-3 text-indigo-400" />

                {e.ticker ? `${e.name} (${e.ticker})` : e.name}

                {e.role && <span className="text-neutral-600">• {e.role}</span>}

              </span>

            ))}

          </div>

        </div>

      )}



      {/* KPI Conditions */}

      {schema.kpi_conditions && schema.kpi_conditions.length > 0 && (

        <div>

          <span className="text-xs text-neutral-500">KPI Conditions</span>

          <div className="space-y-1 mt-1">

            {schema.kpi_conditions.map((kpi, i) => (

              <div key={i} className="text-xs text-neutral-300 flex items-center gap-1.5">

                <span className="w-1.5 h-1.5 rounded-full bg-indigo-400" />

                <span className="font-medium">{kpi.metric}</span>

                <span className="text-neutral-500">{kpi.operator}</span>

                {kpi.value && <span>{kpi.value}</span>}

              </div>

            ))}

          </div>

        </div>

      )}



      {/* Risk Flags */}

      {schema.risk_flags && schema.risk_flags.length > 0 && (

        <div>

          <span className="text-xs text-neutral-500">Risk Flags</span>

          <div className="flex flex-wrap gap-1.5 mt-1">

            {schema.risk_flags.map((flag, i) => (

              <span

                key={i}

                className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-amber-500/5 border border-amber-500/20 text-xs text-amber-400"

              >

                <AlertCircle className="w-3 h-3" />

                {flag}

              </span>

            ))}

          </div>

        </div>

      )}



      {/* Time Horizon */}

      {schema.time_horizon && (

        <div>

          <span className="text-xs text-neutral-500">Time Horizon</span>

          <p className="text-sm text-neutral-200">{schema.time_horizon}</p>

        </div>

      )}

    </div>

  );

}


