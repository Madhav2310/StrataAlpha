<p align="center">
  <strong>StrataAlpha</strong>
</p>

<h1 align="center">Multi-Agent Equity Research Intelligence</h1>

<p align="center">
  A workspace-first platform for thesis decomposition, evidence retrieval, memo synthesis, and adversarial critique.
</p>

<p align="center">
  <a href="#what-it-is">What it is</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#repository-structure">Repository structure</a> ·
  <a href="#quickstart">Quickstart</a> ·
  <a href="#docs">Docs</a>
</p>

---

## What It Is

StrataAlpha is a monorepo for building an institutional-grade research workspace around a multi-agent equity workflow.

It is designed to help an analyst move from a raw thesis to a grounded memo without losing provenance along the way:

- break a thesis into falsifiable claims
- retrieve evidence from a structured corpus
- compare the company against peers
- synthesize a memo with citations
- critique the memo before it reaches a human

The goal is not a chat demo. The goal is a durable research system with traceability, repeatability, and enough structure to support real decision-making.

### At a Glance

| Area | What lives here |
| --- | --- |
| API | FastAPI app with versioned routes and shared contracts |
| Web | Next.js workspace UI for thesis submission and evidence review |
| Worker | Agent orchestration, critique, and workflow execution |
| Ingestion | SEC, transcript, news, and market-data ingestion jobs |
| Data | SQLAlchemy models, Alembic migrations, and shared persistence |
| Retrieval | Hybrid search, reranking, and citation assembly |
| Docs | Product, architecture, and runbook documentation |

## How It Works

```mermaid
flowchart LR
  A[Thesis input] --> B[Thesis decomposer]
  B --> C[Evidence retrieval]
  C --> D[Peer benchmarking]
  D --> E[Memo synthesis]
  E --> F[Critique and validation]
  F --> G[Analyst-ready output]
```

The workflow is intentionally opinionated:

1. A thesis is normalized into structured claims and constraints.
2. Retrieval gathers evidence from the underlying corpus.
3. Peer context is added where relative positioning matters.
4. A memo is generated with citations.
5. A critique pass checks for gaps, unsupported claims, and weak evidence.

## Why It Exists

Financial research tools often fail in the same few ways:

- they summarize without proving
- they answer without citing
- they produce insight without workflow discipline
- they bury the analyst in generic chat output

StrataAlpha is meant to do the opposite.

- Every factual claim should be traceable.
- Every workflow step should be observable.
- Every output should be inspectable and reproducible.
- Every shortcut should be explicit, not hidden.

## Core Capabilities

### Thesis-to-Memo Workflow

The main user experience is a thesis-driven research loop:

- submit a thesis
- scope the company universe
- retrieve supporting and opposing evidence
- synthesize a research memo
- review critique output and citation density

### Ingestion Pipeline

The ingestion layer is built for multiple financial source types:

- SEC filings
- earnings transcripts
- news
- market data
- portfolio uploads

### Retrieval Layer

The retrieval package combines dense and sparse signals, then adds reranking and citation support so the final answer is grounded in the source corpus.

### Agent System

The worker app contains the specialized agents that power the workflow:

- thesis decomposition
- evidence hunting
- peer benchmarking
- memo synthesis
- critique
- portfolio diagnostics

## Repository Structure

```text
strataalpha/
├── apps/
│   ├── api/           FastAPI service and route handlers
│   ├── ingestion/     Ingestion jobs and parsers
│   ├── web/           Next.js workspace UI
│   └── worker/        Agent orchestration and execution
├── packages/
│   ├── clients/       Shared service clients
│   ├── db/            Models, sessions, migrations
│   ├── evals/         Evaluation scaffolding
│   ├── prompts/       Prompt templates
│   ├── retrieval/     Search, reranking, citations
│   └── schemas/       Shared Pydantic contracts
├── docs/              Product, architecture, and runbooks
├── infra/             Docker and compose assets
└── scripts/           Bootstrap, seed, backfill, and eval utilities
```

If you want the deeper architecture view, start with:

- [`docs/architecture/system-overview.md`](docs/architecture/system-overview.md)
- [`docs/architecture/orchestration.md`](docs/architecture/orchestration.md)
- [`docs/architecture/retrieval.md`](docs/architecture/retrieval.md)
- [`docs/product/vision.md`](docs/product/vision.md)

## Tech Stack

- **Backend:** FastAPI, Pydantic, SQLAlchemy, Alembic
- **Worker:** Celery, workflow orchestration, agent logic
- **Retrieval:** pgvector, hybrid search, reranking
- **Frontend:** Next.js, React, Tailwind CSS
- **Data & parsing:** pandas, PyPDF2, pdfminer, pymupdf, BeautifulSoup
- **Infrastructure:** Docker Compose and service-specific Dockerfiles

## Quickstart

### Prerequisites

- Python 3.11+
- Node.js 18+
- Docker and Docker Compose
- PostgreSQL with the `vector`, `pg_trgm`, `unaccent`, and `uuid-ossp` extensions

### Local Setup

```bash
git clone https://github.com/Madhav2310/StrataAlpha.git
cd StrataAlpha
cp .env.template .env
make setup
```

`make setup` installs dependencies, prepares the database, runs migrations, and seeds demo data.

### Run the App

```bash
make run-api
make run-web
```

In separate terminals, you can also run:

```bash
make run-worker
make run-ingestion
```

### Useful Ports

- Web: `http://localhost:3000`
- API: `http://localhost:8100`
- API docs: `http://localhost:8100/docs`

### Helpful Commands

```bash
make test
make lint
make format
make reembed
make backfill-sec
make evals
```

## Docs

The repo includes a full documentation set:

- API docs in [`docs/api/`](docs/api)
- architecture notes in [`docs/architecture/`](docs/architecture)
- product framing in [`docs/product/`](docs/product)
- operational runbooks in [`docs/runbooks/`](docs/runbooks)

If you want the fastest orientation path, read these first:

1. [`docs/product/vision.md`](docs/product/vision.md)
2. [`docs/architecture/system-overview.md`](docs/architecture/system-overview.md)
3. [`docs/runbooks/local-dev.md`](docs/runbooks/local-dev.md)

## Design Principles

StrataAlpha is built around a few non-negotiables:

- **Provenance first** - outputs should point back to source evidence
- **Deterministic orchestration** - workflows should be explicit and inspectable
- **Adversarial validation** - synthesis should be challenged before trust is granted
- **Shared contracts** - API, worker, and web should speak the same schema language
- **Operational clarity** - local setup and runtime behavior should be documented, not guessed

## Status

This repository is intended as a living product and research platform.

The current codebase includes the core structure for:

- the analyst workspace
- the backend services
- the worker orchestration layer
- the ingestion stack
- the shared schema and retrieval packages

## License

Proprietary. All rights reserved.

---

<p align="center">
  Built with an emphasis on provenance, workflow discipline, and research-grade traceability.
</p>
