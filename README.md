<p align="center">

  <img src="docs/logo.svg" width="64" height="64" alt="StrataAlpha" />

</p>



<h1 align="center">StrataAlpha</h1>



<p align="center">

  <strong>Multi-Agent Equity Research Intelligence Platform</strong>

</p>



<p align="center">

  <a href="#architecture">Architecture</a> &middot;

  <a href="#agents">Agent System</a> &middot;

  <a href="#retrieval">Retrieval Pipeline</a> &middot;

  <a href="#quickstart">Quickstart</a> &middot;

  <a href="#deployment">Deployment</a>

</p>



---



## Overview



StrataAlpha is a production-grade, multi-agent orchestration platform for institutional equity research. It decomposes investment theses into falsifiable sub-claims, retrieves grounded evidence from a proprietary corpus of SEC filings, synthesizes cited investment memos, and adversarially stress-tests conclusions through automated critique loops.



Unlike chat-based financial tools, StrataAlpha operates as a **workspace-first research companion** — closer to a Bloomberg Terminal or Sentieo than a chatbot. Every output traces to a source document. Every claim links to a citation. Every conclusion is challenged by an adversarial agent before reaching the analyst.



---



## Architecture



```

┌─────────────────────────────────────────────────────────────────────────────┐

│                          StrataAlpha Platform                                │

├─────────────────────────────────────────────────────────────────────────────┤

│                                                                             │

│  ┌─────────┐    ┌──────────────────────────────────────────────────┐       │

│  │   Web   │◄──►│                   API Gateway                     │       │

│  │ (Next.js)│    │         FastAPI + Pydantic Contracts              │       │

│  └─────────┘    └──────────────────┬───────────────────────────────┘       │

│                                     │                                       │

│                    ┌────────────────┼────────────────────┐                  │

│                    ▼                ▼                    ▼                  │

│  ┌──────────────────┐  ┌─────────────────┐  ┌──────────────────────┐      │

│  │  Workflow Engine  │  │ Retrieval Layer │  │  Ingestion Pipeline  │      │

│  │  (Orchestrator)   │  │  (Hybrid RAG)   │  │  (SEC/Transcripts)   │      │

│  └────────┬─────────┘  └────────┬────────┘  └──────────┬───────────┘      │

│           │                      │                       │                  │

│  ┌────────▼──────────────────────▼───────────────────────▼──────────┐      │

│  │                     Agent Execution Layer                         │      │

│  │  ┌─────────┐ ┌────────┐ ┌──────────┐ ┌─────────┐ ┌──────────┐ │      │

│  │  │Decompose│ │Evidence│ │Benchmark │ │  Memo   │ │ Critique │ │      │

│  │  │  Agent  │ │ Hunter │ │  Agent   │ │Synthesis│ │  Agent   │ │      │

│  │  └─────────┘ └────────┘ └──────────┘ └─────────┘ └──────────┘ │      │

│  └──────────────────────────────────────────────────────────────────┘      │

│                                     │                                       │

│  ┌──────────────────────────────────▼───────────────────────────────┐      │

│  │               PostgreSQL + pgvector + Full-Text Search            │      │

│  │          16,000+ embeddings │ 97 filings │ 50 companies           │      │

│  └──────────────────────────────────────────────────────────────────┘      │

│                                                                             │

└─────────────────────────────────────────────────────────────────────────────┘

```



### System Design Principles



- **Document-grounded outputs** — every claim traces to a specific chunk from an SEC filing with provenance metadata

- **Adversarial validation** — no memo reaches the analyst without passing through a critique agent that identifies unsupported claims, logical gaps, and evidence density failures

- **Explicit orchestration** — deterministic agent DAG execution with retry semantics, partial failure isolation, and full step-level traceability

- **Hybrid retrieval** — pgvector cosine similarity + BM25 keyword matching + metadata-filtered structured queries

- **Production observability** — every agent run is persisted with latency, token usage, model version, and prompt hash for reproducibility and regression testing



---



## Agents



StrataAlpha implements a **6-agent pipeline** with explicit contract boundaries, structured I/O schemas, and deterministic execution ordering:



### 1. Thesis Decomposer



Parses free-form investment theses into structured, falsifiable components using constrained generation with JSON schema enforcement.



- **Input:** Natural language thesis text

- **Output:** `ThesisSchema` — entities, KPI conditions (metric + operator + threshold), risk flags, time horizon, screening hints

- **Model:** GPT-4o with structured output mode

- **Technique:** Chain-of-thought decomposition with entity linking against the company universe



### 2. Evidence Hunter



Retrieves and classifies evidence from the document corpus using multi-strategy retrieval with learned relevance scoring.



- **Input:** Structured thesis schema + company scope

- **Output:** Ranked evidence items with `pro | contra | neutral` classification, claim extraction, and confidence scores

- **Retrieval Strategy:**

  - Semantic search (text-embedding-3-small, 1536d, cosine similarity)

  - Keyword expansion with financial synonym augmentation

  - Section-aware filtering (MD&A, Risk Factors, Financial Statements)

  - Cross-document deduplication with MinHash signatures

- **Reranking:** Cross-encoder reranking with domain-adapted scoring head



### 3. Peer Benchmark Agent



Performs cross-company comparative analysis using normalized financial metrics and relative positioning.



- **Input:** Target entities + KPI conditions

- **Output:** Peer comparison matrix, relative rankings, competitive advantages/risks

- **Technique:** Multi-company evidence alignment with temporal normalization



### 4. Memo Synthesizer



Generates publication-quality investment memos with inline citations linked to specific evidence chunks.



- **Input:** Evidence items + thesis schema + peer benchmarks

- **Output:** Structured markdown memo with numbered citation markers `[1]`, `[2]`, etc.

- **Technique:** Retrieval-augmented generation with citation-constrained decoding — the model is forced to ground every factual claim in a retrieved chunk

- **Post-processing:** Citation verification pass ensures no hallucinated references



### 5. Critique Agent



Adversarial evaluation of the synthesized memo against evidence density thresholds and logical consistency criteria.



- **Input:** Complete memo + evidence set + thesis schema

- **Output:** `CritiqueResult` — overall confidence score, verdict (`strong | moderate | weak | insufficient`), blocking issues, section-by-section evidence density

- **Evaluation Axes:**

  - Unsupported claim detection

  - Evidence-conclusion logical gap analysis

  - Counter-evidence suppression detection

  - Section coverage uniformity

  - Temporal relevance decay scoring



### 6. Portfolio Diagnostics Agent



Contextualizes thesis conclusions against portfolio holdings for position-level impact assessment.



- **Input:** Thesis results + portfolio holdings

- **Output:** Thesis-fit scores per holding, concentration alerts, rebalance suggestions



---



## Retrieval Pipeline



The retrieval layer implements a **multi-stage hybrid search** architecture optimized for financial document retrieval:



```

Query → Query Planning → Parallel Retrieval → Fusion → Reranking → Citation Assembly

              │                    │

              ▼                    ▼

    ┌──────────────────┐   ┌──────────────────┐

    │  Query Expansion │   │  Vector Search    │  (pgvector, cosine, top-k=100)

    │  + Financial     │   │  Keyword Search   │  (tsvector, BM25 ranking)

    │    Synonyms      │   │  Metadata Filter  │  (company, date, doc_type, section)

    └──────────────────┘   └──────────────────┘

                                    │

                                    ▼

                           ┌──────────────────┐

                           │  Reciprocal Rank  │

                           │  Fusion (RRF)     │

                           └────────┬─────────┘

                                    │

                                    ▼

                           ┌──────────────────┐

                           │  Cross-Encoder    │

                           │  Reranking        │

                           └────────┬─────────┘

                                    │

                                    ▼

                           ┌──────────────────┐

                           │  Citation Assembly│

                           │  + Provenance     │

                           └──────────────────┘

```



### Embedding Strategy



| Model | Dimensions | Use Case |

|-------|-----------|----------|

| `text-embedding-3-small` | 1536 | Primary document chunk embeddings |

| Cross-encoder reranker | - | Second-stage relevance scoring |



### Indexing



- **HNSW index** on pgvector columns (`lists=100`, `probes=10`) for sub-linear ANN search

- **GIN index** on tsvector columns for full-text search with financial lexeme configuration

- **B-tree composite indexes** on `(company_id, doc_type, section_label)` for metadata-filtered queries

- **Trigram index** for fuzzy company/ticker matching



---



## Data Model



```sql

companies ──┐

            │ 1:N

documents ──┤──── document_sections ──── chunks (with embeddings)

            │

theses ─────┤──── thesis_runs ──── evidence_items

            │                  └─── agent_runs

            │                  └─── memos

portfolios ─┘──── holdings ──── diagnostics

```



### Corpus Statistics



| Metric | Value |

|--------|-------|

| Companies | 50 |

| SEC Filings | 97 (10-K, 10-Q, 8-K) |

| Document Sections | ~2,400 |

| Indexed Chunks | 16,084 |

| Embedding Vectors | 16,084 × 1536d |

| Avg. Chunk Size | ~512 tokens |



---



## Tech Stack



### Backend

- **Runtime:** Python 3.11, FastAPI, SQLAlchemy 2.0, Pydantic v2

- **Database:** PostgreSQL 16 + pgvector extension

- **Embeddings:** OpenAI text-embedding-3-small (1536d)

- **LLM:** GPT-4o (structured output), Claude 3.5 Sonnet (critique/eval)

- **Orchestration:** Custom DAG-based workflow engine with step-level persistence

- **Queue:** Redis-backed task queue for async workflow execution

- **Observability:** Structured logging, agent-level traces, token/latency metrics



### Frontend

- **Framework:** Next.js 14 (App Router, React Server Components)

- **Language:** TypeScript 5.5 (strict mode)

- **Styling:** Tailwind CSS 3.4, custom design system

- **Layout:** Three-panel workspace (thesis input → evidence board → synthesis output)

- **Interactions:** Citation cross-linking, evidence-memo highlighting, real-time agent progress



### Infrastructure

- **Containerization:** Docker multi-stage builds

- **Orchestration:** Docker Compose (local), Kubernetes (production)

- **IaC:** Terraform modules for cloud deployment

- **CI/CD:** GitHub Actions with build/test/deploy pipeline



---



## Quickstart



### Prerequisites

- Docker & Docker Compose

- OpenAI API key (for embeddings + LLM)



### Local Development



```bash

# Clone

git clone https://github.com/your-org/strataalpha.git

cd strataalpha



# Start all services

cp .env.example .env  # Add your API keys

docker compose -f infra/compose/docker-compose.yml up -d



# Run migrations

docker compose exec api alembic upgrade head



# Seed demo data (50 companies, 97 filings)

docker compose exec api python scripts/seed_demo_data.py



# Access

# Web UI:  http://localhost:3000

# API:     http://localhost:8000/docs

# Postgres: localhost:5432

```



### Without Docker



```bash

# Backend

cd apps/api

python -m venv venv && source venv/bin/activate

pip install -e "../../[dev]"

uvicorn main:app --port 8001



# Frontend

cd apps/web

npm install && npm run dev -- -p 3001

```



---



## Deployment



### Production Architecture



```

                    ┌─────────────────┐

                    │   CloudFlare    │

                    │   (CDN + WAF)   │

                    └────────┬────────┘

                             │

                    ┌────────▼────────┐

                    │   Load Balancer │

                    └────┬───────┬────┘

                         │       │

              ┌──────────▼──┐  ┌─▼──────────────┐

              │  Web (3x)   │  │  API (3x)      │

              │  Next.js    │  │  FastAPI        │

              └─────────────┘  └───────┬────────┘

                                       │

                         ┌─────────────┼─────────────┐

                         │             │             │

              ┌──────────▼──┐  ┌──────▼──────┐  ┌──▼──────────┐

              │  Workers     │  │  PostgreSQL │  │  Redis      │

              │  (Auto-scale)│  │  (HA + R/R) │  │  (Cluster)  │

              └─────────────┘  └─────────────┘  └─────────────┘

```



### Infrastructure as Code



```bash

cd infra/terraform

terraform init

terraform plan -var-file=prod.tfvars

terraform apply

```



---



## Evaluation & Observability



StrataAlpha includes a built-in evaluation framework for continuous quality monitoring:



| Metric | Description | Target |

|--------|-------------|--------|

| Citation Coverage | % of factual claims with evidence citations | > 90% |

| Unsupported Claims | Claims without grounding in retrieved chunks | < 5% |

| Retrieval Relevance | nDCG@10 of retrieved chunks vs. golden set | > 0.75 |

| Evidence Balance | Ratio of pro:contra evidence surfaced | 0.3–0.7 |

| Latency P95 | End-to-end workflow completion time | < 120s |

| Critique Pass Rate | % of memos passing without blocking issues | > 70% |



### Agent Tracing



Every workflow execution produces a structured trace:



```json

{

  "workflow_id": "wf_8a3b...",

  "status": "completed",

  "total_latency_ms": 47230,

  "steps": [

    {"agent": "thesis_decomposer", "latency_ms": 3200, "status": "success", "tokens": 1840},

    {"agent": "evidence_hunter", "latency_ms": 12400, "status": "success", "chunks_retrieved": 42},

    {"agent": "peer_benchmark", "latency_ms": 8100, "status": "success", "companies_compared": 3},

    {"agent": "memo_synthesizer", "latency_ms": 15600, "status": "success", "citations": 18},

    {"agent": "critique", "latency_ms": 7930, "status": "success", "confidence": 0.78}

  ]

}

```



---



## Project Structure



```

strataalpha/

├── apps/

│   ├── api/              # FastAPI service (routes, services, repos)

│   ├── worker/           # Agent orchestration & workflow execution

│   ├── ingestion/        # SEC filing ingestion & embedding pipeline

│   └── web/              # Next.js workspace UI

├── packages/

│   ├── db/               # SQLAlchemy models, migrations

│   ├── schemas/          # Pydantic contracts (shared types)

│   ├── retrieval/        # Hybrid search, reranking, citation assembly

│   ├── prompts/          # Versioned prompt templates per agent

│   └── evals/            # Evaluation datasets, metrics, runners

├── infra/

│   ├── docker/           # Multi-stage Dockerfiles

│   ├── compose/          # Local development compose

│   ├── k8s/              # Kubernetes manifests

│   └── terraform/        # Cloud infrastructure modules

├── scripts/              # Bootstrap, seed, backfill utilities

└── tests/                # Integration, e2e, evaluation tests

```



---



## Research & Approach



StrataAlpha's design draws from recent advances in:



- **Agentic RAG** — multi-step retrieval with query planning and self-reflection (Asai et al., 2024)

- **Structured generation** — JSON schema-constrained decoding for reliable agent I/O

- **Adversarial evaluation** — automated red-teaming of generated content (Perez et al., 2022)

- **Hybrid retrieval fusion** — Reciprocal Rank Fusion combining dense and sparse signals (Cormack et al., 2009)

- **Citation-grounded generation** — attribution-constrained decoding ensuring factual grounding (Gao et al., 2023)

- **Financial NLP** — domain-adapted chunking strategies for SEC filing structure (EDGAR conventions)



---



## License



Proprietary. All rights reserved.



---



<p align="center">

  <sub>Built with obsessive attention to provenance, traceability, and adversarial rigor.</sub>

</p>


