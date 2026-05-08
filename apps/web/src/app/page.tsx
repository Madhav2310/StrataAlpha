"use client";



import { useState, useCallback, useEffect } from "react";

import { ThesisInputPanel } from "@/components/workspace/thesis-input-panel";

import { EvidencePanel } from "@/components/workspace/evidence-panel";

import { SynthesisPanel } from "@/components/workspace/synthesis-panel";

import { getCompanies, runThesis, type Company, type WorkflowResult } from "@/lib/api";



export type WorkflowPhase =

  | "idle"

  | "submitting"

  | "running"

  | "complete"

  | "error";



export default function WorkspacePage() {

  const [companies, setCompanies] = useState<Company[]>([]);

  const [phase, setPhase] = useState<WorkflowPhase>("idle");

  const [result, setResult] = useState<WorkflowResult | null>(null);

  const [error, setError] = useState<string | null>(null);

  const [elapsed, setElapsed] = useState(0);

  const [highlightedCitation, setHighlightedCitation] = useState<number | null>(null);



  useEffect(() => {

    getCompanies({ limit: 200 })

      .then((res) => setCompanies(res.companies))

      .catch(() => {});

  }, []);



  useEffect(() => {

    if (phase !== "running" && phase !== "submitting") return;

    const interval = setInterval(() => setElapsed((e) => e + 1), 1000);

    return () => clearInterval(interval);

  }, [phase]);



  const handleRunThesis = useCallback(

    async (thesis: string, title: string, companyIds: string[], horizon: string) => {

      setPhase("submitting");

      setError(null);

      setResult(null);

      setElapsed(0);



      await new Promise((r) => setTimeout(r, 200));

      setPhase("running");



      try {

        const res = await runThesis({

          text: thesis,

          title: title || undefined,

          company_ids: companyIds.length > 0 ? companyIds : undefined,

          horizon: horizon || undefined,

          auto_run: true,

        });

        setResult(res);

        setPhase("complete");

      } catch (err: unknown) {

        setError(err instanceof Error ? err.message : String(err));

        setPhase("error");

      }

    },

    []

  );



  const handleReset = useCallback(() => {

    setPhase("idle");

    setResult(null);

    setError(null);

    setElapsed(0);

    setHighlightedCitation(null);

  }, []);



  return (

    <div className="workspace-grid h-full">

      <div className="workspace-left">

        <ThesisInputPanel

          companies={companies}

          phase={phase}

          elapsed={elapsed}

          result={result}

          error={error}

          onRun={handleRunThesis}

          onReset={handleReset}

        />

      </div>

      <div className="workspace-center">

        <EvidencePanel

          phase={phase}

          items={result?.evidence_items ?? []}

          highlightedCitation={highlightedCitation}

          onCitationHover={setHighlightedCitation}

        />

      </div>

      <div className="workspace-right">

        <SynthesisPanel

          phase={phase}

          result={result}

          highlightedCitation={highlightedCitation}

          onCitationClick={setHighlightedCitation}

        />

      </div>

    </div>

  );

}


