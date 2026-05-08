/**

 * StrataAlpha API Client

 * Every function here calls a REAL backend endpoint.

 * No mocks. No fallbacks. If the backend is down, errors surface to the UI.

 */



const BASE = "/api/v1";



// --- Core Request ---



async function request<T>(path: string, options?: RequestInit): Promise<T> {

  const res = await fetch(`${BASE}${path}`, {

    headers: { "Content-Type": "application/json", ...options?.headers },

    ...options,

  });



  if (!res.ok) {

    const body = await res.text().catch(() => "");

    const message = body || res.statusText || `HTTP ${res.status}`;

    throw new ApiError(res.status, message, path);

  }



  return res.json();

}



export class ApiError extends Error {

  constructor(

    public status: number,

    public body: string,

    public endpoint: string

  ) {

    super(`API ${status} on ${endpoint}: ${body}`);

    this.name = "ApiError";

  }

}



// --- Health Check ---



export async function checkHealth(): Promise<{ status: string }> {

  const res = await fetch("/api/health", { signal: AbortSignal.timeout(5000) });

  if (!res.ok) throw new Error("Backend unreachable");

  return res.json();

}



// --- Companies ---



export interface Company {

  id: string;

  ticker: string;

  name: string;

  sector: string;

  industry: string;

  country: string;

  primary_exchange: string | null;

}



export interface CompanyListResponse {

  companies: Company[];

  total: number;

}



export async function getCompanies(params?: {

  limit?: number;

  offset?: number;

  search?: string;

  sector?: string;

}): Promise<CompanyListResponse> {

  const query = new URLSearchParams();

  if (params?.limit) query.set("limit", String(params.limit));

  if (params?.offset) query.set("offset", String(params.offset));

  if (params?.search) query.set("search", params.search);

  if (params?.sector) query.set("sector", params.sector);

  const qs = query.toString();

  return request(`/companies${qs ? `?${qs}` : ""}`);

}



// --- Documents ---



export interface Document {

  id: string;

  company_id: string;

  doc_type: string;

  title: string;

  published_at: string;

  fiscal_year?: number;

  fiscal_quarter?: number;

  source?: string;

}



export interface DocumentListResponse {

  documents: Document[];

  total: number;

  limit: number;

  offset: number;

}



export async function getDocuments(params?: {

  limit?: number;

  offset?: number;

  company_id?: string;

  doc_type?: string;

}): Promise<DocumentListResponse> {

  const query = new URLSearchParams();

  if (params?.limit) query.set("limit", String(params.limit));

  if (params?.offset) query.set("offset", String(params.offset));

  if (params?.company_id) query.set("company_id", params.company_id);

  if (params?.doc_type) query.set("doc_type", params.doc_type);

  const qs = query.toString();

  return request(`/documents${qs ? `?${qs}` : ""}`);

}



export interface DocumentSection {

  section_id: string;

  document_id: string;

  label: string;

  order_index: number;

  chunk_count: number;

}



export async function getDocumentSections(documentId: string): Promise<{ sections: DocumentSection[] }> {

  return request(`/documents/${documentId}/sections`);

}



export interface DocumentChunk {

  chunk_id: string;

  section_id: string;

  text: string;

  order_index: number;

  token_count: number;

}



export async function getDocumentChunks(documentId: string): Promise<{ chunks: DocumentChunk[] }> {

  return request(`/documents/${documentId}/chunks`);

}



// --- Ingestion ---



export interface IngestRequest {

  ticker?: string;

  cik?: string;

  filing_types?: string[];

  max_filings?: number;

}



export interface IngestResult {

  accession: string;

  status: string;

  sections: number;

  chunks: number;

  embeddings: number;

  error: string;

}



export interface IngestResponse {

  ticker: string;

  cik: string;

  total_filings: number;

  successful: number;

  skipped: number;

  failed: number;

  results: IngestResult[];

}



export async function ingestDocuments(data: IngestRequest): Promise<IngestResponse> {

  return request("/documents/ingest", {

    method: "POST",

    body: JSON.stringify(data),

  });

}



// --- Search ---



export interface SearchRequest {

  query: string;

  company_ids?: string[];

  doc_types?: string[];

  section_labels?: string[];

  top_k?: number;

}



export interface SearchResult {

  chunk_id: string;

  document_id: string;

  text: string;

  similarity: number;

  keyword_match?: boolean;

  company_id?: string;

  doc_type?: string;

  section_label?: string;

  section_title?: string;

  document_title?: string;

  filing_date?: string;

}



export interface SearchResponse {

  results: SearchResult[];

  total: number;

}



export async function searchDocuments(data: SearchRequest): Promise<SearchResponse> {

  return request("/search", {

    method: "POST",

    body: JSON.stringify(data),

  });

}



// --- Thesis Workflow ---



export interface ThesisRunRequest {

  text: string;

  title?: string;

  horizon?: string;

  company_ids?: string[];

  auto_run?: boolean;

}



export interface WorkflowStep {

  agent_name: string;

  status: string;

  latency_ms: number;

  timestamp: string;

}



export interface ThesisSchema {

  thesis_type?: string;

  entities?: Array<{ name: string; ticker?: string; role?: string }>;

  kpi_conditions?: Array<{ metric: string; operator: string; value?: string }>;

  risk_flags?: string[];

  screening_hints?: string[];

  time_horizon?: string;

  [key: string]: unknown;

}



export interface EvidenceItem {

  company_id: string;

  document_id?: string;

  chunk_id?: string;

  section_label?: string;

  role: "pro" | "contra" | "neutral";

  theme: string;

  claim: string;

  score: number;

  chunk_text?: string;

}



export interface CritiqueIssue {

  type: string;

  severity: string;

  location: string;

  description: string;

  suggestion: string;

}



export interface CritiqueResult {

  overall_confidence: number;

  verdict: string;

  has_blocking_issues: boolean;

  issues_count: number;

  summary: string;

  issues: CritiqueIssue[];

  section_scores: Record<string, { evidence_density: number; notes: string }>;

}



export interface WorkflowResult {

  workflow_id: string;

  status: string;

  thesis_schema: ThesisSchema;

  evidence_items: EvidenceItem[];

  memo_markdown: string;

  memo_title: string;

  critique: CritiqueResult;

  peer_benchmark: unknown;

  steps: WorkflowStep[];

}



export async function runThesis(data: ThesisRunRequest): Promise<WorkflowResult> {

  return request("/theses", {

    method: "POST",

    body: JSON.stringify({ ...data, auto_run: true }),

  });

}


