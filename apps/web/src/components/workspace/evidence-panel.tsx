"use client";



import { useState } from "react";

import { clsx } from "clsx";

import {

  Scale,

  ChevronDown,

  FileText,

  Building2,

  BookOpen,

} from "lucide-react";

import type { EvidenceItem } from "@/lib/api";

import type { WorkflowPhase } from "@/app/page";



interface EvidencePanelProps {

  phase: WorkflowPhase;

  items: EvidenceItem[];

  highlightedCitation: number | null;

  onCitationHover: (index: number | null) => void;

}



const ROLE_CONFIG = {

  pro: {

    label: "Supporting",

    accent: "text-emerald-400",

    border: "border-emerald-500/20",

    bg: "bg-emerald-500/5",

    badge: "bg-emerald-500/10 text-emerald-400 border-emerald-500/20",

    dot: "bg-emerald-400",

  },

  contra: {

    label: "Contradicting",

    accent: "text-red-400",

    border: "border-red-500/20",

    bg: "bg-red-500/5",

    badge: "bg-red-500/10 text-red-400 border-red-500/20",

    dot: "bg-red-400",

  },

  neutral: {

    label: "Contextual",

    accent: "text-neutral-400",

    border: "border-white/[0.06]",

    bg: "bg-white/[0.02]",

    badge: "bg-white/[0.05] text-neutral-400 border-white/[0.08]",

    dot: "bg-neutral-500",

  },

} as const;



type RoleFilter = "all" | "pro" | "contra" | "neutral";



export function EvidencePanel({

  phase,

  items,

  highlightedCitation,

  onCitationHover,

}: EvidencePanelProps) {

  const [roleFilter, setRoleFilter] = useState<RoleFilter>("all");

  const [expandedItem, setExpandedItem] = useState<number | null>(null);



  const isIdle = phase === "idle";

  const isRunning = phase === "running" || phase === "submitting";



  const pro = items.filter((i) => i.role === "pro");

  const contra = items.filter((i) => i.role === "contra");

  const neutral = items.filter((i) => i.role === "neutral");



  const filteredItems = roleFilter === "all" ? items : items.filter((i) => i.role === roleFilter);



  return (

    <div className="h-full flex flex-col overflow-hidden">

      {/* Panel Header */}

      <div className="shrink-0 px-4 py-3 border-b border-white/[0.06] flex items-center justify-between">

        <div className="flex items-center gap-2">

          <Scale className="w-4 h-4 text-indigo-400" />

          <span className="text-sm font-medium text-neutral-200">Evidence</span>

          {items.length > 0 && (

            <span className="text-xs text-neutral-500">({items.length})</span>

          )}

        </div>



        {/* Role filter pills */}

        {items.length > 0 && (

          <div className="flex items-center gap-1">

            <FilterPill active={roleFilter === "all"} onClick={() => setRoleFilter("all")} label="All" />

            <FilterPill

              active={roleFilter === "pro"}

              onClick={() => setRoleFilter("pro")}

              label={`${pro.length} Pro`}

              color="text-emerald-400"

            />

            <FilterPill

              active={roleFilter === "contra"}

              onClick={() => setRoleFilter("contra")}

              label={`${contra.length} Con`}

              color="text-red-400"

            />

            <FilterPill

              active={roleFilter === "neutral"}

              onClick={() => setRoleFilter("neutral")}

              label={`${neutral.length}`}

              color="text-neutral-500"

            />

          </div>

        )}

      </div>



      {/* Content */}

      <div className="flex-1 overflow-y-auto">

        {/* Idle state */}

        {isIdle && (

          <div className="flex flex-col items-center justify-center h-full text-center px-8">

            <Scale className="w-8 h-8 text-neutral-700 mb-3" />

            <p className="text-sm text-neutral-500">

              Evidence will appear here after your thesis is analyzed.

            </p>

            <p className="text-xs text-neutral-600 mt-2">

              The Evidence Hunter searches 16,000+ document chunks for supporting and contradicting signals.

            </p>

          </div>

        )}



        {/* Running state */}

        {isRunning && (

          <div className="flex flex-col items-center justify-center h-full text-center px-8">

            <div className="relative">

              <div className="w-12 h-12 rounded-full border-2 border-indigo-500/20 border-t-indigo-500 animate-spin" />

            </div>

            <p className="text-sm text-neutral-400 mt-4">

              Searching for evidence...

            </p>

            <p className="text-xs text-neutral-600 mt-1">

              Hybrid retrieval: vector similarity + keyword matching + metadata filters

            </p>

          </div>

        )}



        {/* Results */}

        {phase === "complete" && items.length === 0 && (

          <div className="flex flex-col items-center justify-center h-full text-center px-8">

            <p className="text-sm text-amber-400">No evidence found.</p>

            <p className="text-xs text-neutral-500 mt-2">

              Try selecting specific companies that have documents ingested in the system.

            </p>

          </div>

        )}



        {phase === "complete" && filteredItems.length > 0 && (

          <div className="p-3 space-y-2">

            {filteredItems.map((item, idx) => {

              const globalIdx = items.indexOf(item);

              const config = ROLE_CONFIG[item.role as keyof typeof ROLE_CONFIG] ?? ROLE_CONFIG.neutral;

              const isHighlighted = highlightedCitation === globalIdx + 1;

              const isExpanded = expandedItem === globalIdx;



              return (

                <div

                  key={globalIdx}

                  className={clsx(

                    "border rounded-lg p-3 transition-all cursor-pointer",

                    config.border,

                    config.bg,

                    isHighlighted && "ring-1 ring-indigo-500/50 border-indigo-500/30"

                  )}

                  onMouseEnter={() => onCitationHover(globalIdx + 1)}

                  onMouseLeave={() => onCitationHover(null)}

                  onClick={() => setExpandedItem(isExpanded ? null : globalIdx)}

                >

                  {/* Header */}

                  <div className="flex items-start gap-2">

                    {/* Citation number */}

                    <span className="shrink-0 w-5 h-5 rounded bg-white/[0.06] flex items-center justify-center text-xs font-mono text-neutral-400">

                      {globalIdx + 1}

                    </span>



                    <div className="flex-1 min-w-0">

                      <p className="text-sm text-neutral-200 font-medium leading-tight">

                        {item.claim || "Evidence chunk"}

                      </p>



                      {/* Meta */}

                      <div className="flex items-center gap-2 mt-1.5 text-xs text-neutral-600 flex-wrap">

                        <span className={clsx("px-1.5 py-0.5 rounded border text-2xs", config.badge)}>

                          {config.label}

                        </span>

                        {item.theme && (

                          <span className="text-neutral-500">{item.theme}</span>

                        )}

                        {item.section_label && (

                          <span className="flex items-center gap-0.5">

                            <BookOpen className="w-3 h-3" />

                            {item.section_label}

                          </span>

                        )}

                      </div>

                    </div>



                    {/* Score */}

                    <span className={clsx("shrink-0 text-xs font-mono tabular-nums", config.accent)}>

                      {(item.score * 100).toFixed(0)}%

                    </span>

                  </div>



                  {/* Expanded: source text */}

                  {isExpanded && item.chunk_text && (

                    <div className="mt-3 pt-3 border-t border-white/[0.06]">

                      <div className="flex items-center gap-1.5 mb-1.5 text-xs text-neutral-500">

                        <FileText className="w-3 h-3" />

                        <span>Source text</span>

                        {item.company_id && (

                          <>

                            <span className="text-neutral-700">•</span>

                            <Building2 className="w-3 h-3" />

                            <span>{item.company_id}</span>

                          </>

                        )}

                      </div>

                      <p className="text-xs text-neutral-400 leading-relaxed max-h-40 overflow-y-auto">

                        {item.chunk_text}

                      </p>

                    </div>

                  )}



                  {/* Expand indicator */}

                  {item.chunk_text && (

                    <div className="flex justify-center mt-1">

                      <ChevronDown

                        className={clsx(

                          "w-3 h-3 text-neutral-700 transition-transform",

                          isExpanded && "rotate-180"

                        )}

                      />

                    </div>

                  )}

                </div>

              );

            })}

          </div>

        )}

      </div>

    </div>

  );

}



function FilterPill({

  active,

  onClick,

  label,

  color,

}: {

  active: boolean;

  onClick: () => void;

  label: string;

  color?: string;

}) {

  return (

    <button

      onClick={onClick}

      className={clsx(

        "px-2 py-0.5 text-xs rounded transition-colors",

        active

          ? "bg-white/[0.08] text-neutral-200"

          : clsx("text-neutral-500 hover:text-neutral-300", color)

      )}

    >

      {label}

    </button>

  );

}


