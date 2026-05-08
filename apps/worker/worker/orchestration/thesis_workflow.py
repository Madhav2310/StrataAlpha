"""Thesis Analysis Workflow — the core research pipeline.



Orchestrates:

1. Thesis Decomposer → structured schema

2. Evidence Hunter → pro/contra evidence

3. Memo Synthesizer → cited research memo

4. Critique Agent → validate memo claims, flag gaps

5. Peer Benchmark Agent → compare target vs peers on KPIs

"""



import uuid

from datetime import datetime, timezone

from typing import Any



import structlog



from apps.worker.worker.agents.thesis_decomposer import (

    ThesisDecomposerInput,

    run_thesis_decomposer,

)

from apps.worker.worker.agents.evidence_hunter import (

    EvidenceHunterInput,

    run_evidence_hunter,

)

from apps.worker.worker.agents.memo_synthesizer import (

    MemoSynthesizerInput,

    run_memo_synthesizer,

)

from apps.worker.worker.agents.critique import (

    CritiqueInput,

    run_critique,

)

from apps.worker.worker.agents.peer_benchmark import (

    PeerBenchmarkInput,

    run_peer_benchmark,

)



logger = structlog.get_logger()





class WorkflowResult:

    """Container for a complete workflow run result."""



    def __init__(self):

        self.workflow_id: str = str(uuid.uuid4())

        self.status: str = "running"

        self.started_at: datetime = datetime.now(timezone.utc)

        self.ended_at: datetime | None = None

        self.steps: list[dict[str, Any]] = []

        self.thesis_schema: dict[str, Any] = {}

        self.evidence_items: list[dict[str, Any]] = []

        self.memo_markdown: str = ""

        self.memo_title: str = ""

        self.critique: dict[str, Any] = {}

        self.peer_benchmark: dict[str, Any] = {}

        self.error: str | None = None



    def record_step(self, agent_name: str, status: str, latency_ms: int, output: Any = None):

        self.steps.append({

            "agent_name": agent_name,

            "status": status,

            "latency_ms": latency_ms,

            "timestamp": datetime.now(timezone.utc).isoformat(),

        })



    def mark_complete(self):

        self.status = "completed"

        self.ended_at = datetime.now(timezone.utc)



    def mark_failed(self, error: str):

        self.status = "failed"

        self.error = error

        self.ended_at = datetime.now(timezone.utc)





def _derive_metrics_from_schema(thesis_schema: dict[str, Any]) -> list[str]:

    """Extract comparison metrics from thesis schema for peer benchmarking."""

    metrics: list[str] = []



    # Extract KPI names

    for cond in thesis_schema.get("kpi_conditions", []):

        name = cond.get("name", "")

        if name:

            metrics.append(name)



    # Add risk flags as comparison topics

    for flag in thesis_schema.get("risk_flags", []):

        metrics.append(flag)



    # Fallback metrics if none derived

    if not metrics:

        metrics = ["revenue growth", "operating margins", "competitive position"]



    return metrics[:8]  # Cap at 8 to limit API calls





async def run_thesis_workflow(

    thesis_id: str,

    raw_text: str,

    title: str = "",

    horizon: str | None = None,

    universe_filter: dict[str, Any] | None = None,

    company_ids: list[str] | None = None,

    portfolio_context: dict[str, Any] | None = None,

    db_session=None,

) -> WorkflowResult:

    """Execute the full thesis analysis workflow.



    This is the primary research pipeline. It runs sequentially:

    decompose → hunt evidence → synthesize memo → critique → benchmark.



    Args:

        thesis_id: UUID of the thesis being analyzed.

        raw_text: Natural-language thesis text.

        title: Optional title for the thesis.

        horizon: Time horizon hint.

        universe_filter: Optional filter for company universe.

        company_ids: Explicit list of companies to analyze.

        portfolio_context: Optional portfolio data for diagnostics.

        db_session: Async SQLAlchemy session for retrieval queries.



    Returns:

        WorkflowResult with structured outputs from each step.

    """

    result = WorkflowResult()



    logger.info("thesis_workflow.started", thesis_id=thesis_id, workflow_id=result.workflow_id)



    try:

        # Step 1: Thesis Decomposition

        logger.info("thesis_workflow.step", step="thesis_decomposer", status="running")



        decomposer_output = await run_thesis_decomposer(

            ThesisDecomposerInput(

                thesis_id=thesis_id,

                raw_text=raw_text,

                horizon=horizon,

                universe_filter=universe_filter or {},

            )

        )



        result.thesis_schema = decomposer_output.parsed.model_dump()

        result.record_step(

            "thesis_decomposer", "completed", decomposer_output.latency_ms

        )



        logger.info(

            "thesis_workflow.step",

            step="thesis_decomposer",

            status="completed",

            latency_ms=decomposer_output.latency_ms,

            entities=len(decomposer_output.parsed.entities),

            conditions=len(decomposer_output.parsed.kpi_conditions),

        )



        # Step 2: Evidence Hunting

        logger.info("thesis_workflow.step", step="evidence_hunter", status="running")



        # Use company_ids from input or extract from decomposer entities

        target_companies = company_ids or []



        evidence_output = await run_evidence_hunter(

            EvidenceHunterInput(

                thesis_run_id=thesis_id,

                thesis_schema=result.thesis_schema,

                company_ids=target_companies,

                retrieval_budget_per_company=12,

            ),

            db_session=db_session,

        )



        result.evidence_items = [

            item.model_dump() for item in evidence_output.evidence_items

        ]

        result.record_step(

            "evidence_hunter", "completed", evidence_output.latency_ms

        )



        logger.info(

            "thesis_workflow.step",

            step="evidence_hunter",

            status="completed",

            latency_ms=evidence_output.latency_ms,

            evidence_count=len(result.evidence_items),

        )



        # Step 3: Memo Synthesis

        logger.info("thesis_workflow.step", step="memo_synthesizer", status="running")



        memo_output = await run_memo_synthesizer(

            MemoSynthesizerInput(

                thesis_run_id=thesis_id,

                thesis_title=title or "Investment Thesis Analysis",

                thesis_text=raw_text,

                thesis_schema=result.thesis_schema,

                evidence_items=result.evidence_items,

                portfolio_context=portfolio_context,

            )

        )



        result.memo_markdown = memo_output.content_markdown

        result.memo_title = memo_output.title

        result.record_step(

            "memo_synthesizer", "completed", memo_output.latency_ms

        )



        logger.info(

            "thesis_workflow.step",

            step="memo_synthesizer",

            status="completed",

            latency_ms=memo_output.latency_ms,

        )



        # Step 4: Critique (validate memo)

        logger.info("thesis_workflow.step", step="critique", status="running")



        critique_output = await run_critique(

            CritiqueInput(

                memo_id=result.workflow_id,

                memo_markdown=result.memo_markdown,

                thesis_text=raw_text,

                thesis_schema=result.thesis_schema,

                evidence_items=result.evidence_items,

                critique_mode="full",

            )

        )



        result.critique = {

            "overall_confidence": critique_output.overall_confidence,

            "verdict": critique_output.verdict,

            "has_blocking_issues": critique_output.has_blocking_issues,

            "issues_count": len(critique_output.issues),

            "summary": critique_output.summary,

            "issues": [i.model_dump() for i in critique_output.issues],

            "section_scores": {k: v.model_dump() for k, v in critique_output.section_scores.items()},

        }

        result.record_step("critique", "completed", critique_output.latency_ms)



        logger.info(

            "thesis_workflow.step",

            step="critique",

            status="completed",

            latency_ms=critique_output.latency_ms,

            verdict=critique_output.verdict,

            blocking_issues=critique_output.has_blocking_issues,

        )



        # Step 4b: If blocking issues, re-synthesize memo with critique context

        if critique_output.has_blocking_issues and result.evidence_items:

            logger.info("thesis_workflow.step", step="memo_revision", status="running")



            revision_output = await run_memo_synthesizer(

                MemoSynthesizerInput(

                    thesis_run_id=thesis_id,

                    thesis_title=title or "Investment Thesis Analysis",

                    thesis_text=raw_text,

                    thesis_schema=result.thesis_schema,

                    evidence_items=result.evidence_items,

                    portfolio_context=portfolio_context,

                    output_style="standard",

                )

            )



            result.memo_markdown = revision_output.content_markdown

            result.memo_title = revision_output.title

            result.record_step("memo_revision", "completed", revision_output.latency_ms)



            logger.info(

                "thesis_workflow.step",

                step="memo_revision",

                status="completed",

                latency_ms=revision_output.latency_ms,

            )



        # Step 5: Peer Benchmark (if multiple companies)

        if len(target_companies) >= 2:

            logger.info("thesis_workflow.step", step="peer_benchmark", status="running")



            # First company is target, rest are peers

            peer_metrics = _derive_metrics_from_schema(result.thesis_schema)



            benchmark_output = await run_peer_benchmark(

                PeerBenchmarkInput(

                    target_company_id=target_companies[0],

                    peer_company_ids=target_companies[1:],

                    metrics=peer_metrics,

                    thesis_run_id=thesis_id,

                    thesis_schema=result.thesis_schema,

                ),

                db_session=db_session,

            )



            result.peer_benchmark = {

                "target_company_id": benchmark_output.target_company_id,

                "peer_company_ids": benchmark_output.peer_company_ids,

                "overall_position": benchmark_output.overall_position,

                "key_advantages": benchmark_output.key_advantages,

                "key_risks": benchmark_output.key_risks,

                "comparisons": [c.model_dump() for c in benchmark_output.comparisons],

            }

            result.record_step("peer_benchmark", "completed", benchmark_output.latency_ms)



            logger.info(

                "thesis_workflow.step",

                step="peer_benchmark",

                status="completed",

                latency_ms=benchmark_output.latency_ms,

                position=benchmark_output.overall_position,

            )



        # Mark workflow complete

        result.mark_complete()

        logger.info(

            "thesis_workflow.completed",

            workflow_id=result.workflow_id,

            total_steps=len(result.steps),

        )



    except Exception as e:

        result.mark_failed(str(e))

        logger.error(

            "thesis_workflow.failed",

            workflow_id=result.workflow_id,

            error=str(e),

        )

        raise



    return result


