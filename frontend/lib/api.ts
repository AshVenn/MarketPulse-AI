export const API_URL = (process.env.NEXT_PUBLIC_API_URL || 'http://127.0.0.1:8000').replace(/\/$/, '')

export interface Company { ticker: string; name: string }
export interface HistoricalProvenance { dataset_name: string; dataset_url: string; external_id: string; publication_date: string }
interface AnalysisIdentity { analysis_mode: 'live' | 'historical'; as_of_date: string | null; lookback_days: number | null }
export type Label = 'positive' | 'negative' | 'neutral'
export interface Counts { positive: number; negative: number; neutral: number }
export interface Prediction { predicted_label: Label; sentiment_score: number; confidence: number;
  probability_positive: number; probability_negative: number; probability_neutral: number; model_name: string; analyzed_at: string }
export interface NewsRecord {
  status: 'scored' | 'unscored' | 'failed' | 'context_only'
  error: string | null
  prediction: Prediction | null
  document: { id: string; title: string; publisher: string | null; source: string; published_at: string | null;
    collected_at: string; source_seen_at: string | null; sentiment_eligible: boolean; url: string; historical: HistoricalProvenance | null;
    provenance: {source:string; url:string; publisher:string | null; published_at:string | null}[] }
}
export interface Sentiment {
  datasets: string[];
  label_counts: Counts; total_documents: number; eligible_documents: number; scored_documents: number
  context_only_documents: number; mean_sentiment: number | null; mean_confidence: number | null; coverage: number | null
}
export interface SourceResult { source: string; status: string; error: string | null; http_status: number | null; retry_after_seconds: number | null }
export interface TraceStep { node: string; decision: string; reason: string; status: string; duration_ms: number;
  warnings: string[]; started_at: string; finished_at: string; input_counts: Record<string,number>; output_counts: Record<string,number> }
export interface RunItem extends AnalysisIdentity { run_id: string; ticker: string; status: string; started_at: string; finished_at: string }
export interface Run extends RunItem {
  request: { lookback_days: number; max_documents: number; collection_mode: string }
  evidence: { company: string; period_start: string; period_end: string; sentiment: Sentiment;
    documents: (Citation & {prediction:Prediction | null})[]; limitations: string[] }
  evidence_quality: { available_documents: number; eligible_documents: number; scored_documents: number;
    minimum_sample: number; minimum_sample_reached: boolean; scored_publication_dates: number;
    scored_without_publication_date: number; scored_publishers: number; enabled_collection_sources: string[];
    available_evidence_sources: string[]; sources_with_issues: string[]; eligible_document_coverage: number | null }
  collection_rounds: { number: number; strategy: string; accepted_documents: number; sources: SourceResult[] }[]
  source_failures: SourceResult[]; warnings: string[]; trace: TraceStep[]; report?: Report
}
export interface ReportItem extends AnalysisIdentity { report_id: string; run_id: string; ticker: string; language: 'en' | 'fr'; created_at: string;
  generation_status: string; validation_status: string }
export interface Claim { text: string; citations: string[] }
export interface Citation { document_id: string; title: string; kind: string; publisher: string | null; source: string;
  url: string; published_at: string | null; historical: HistoricalProvenance | null }
export interface Report extends ReportItem {
  datasets: string[];
  company: string; period_start: string; period_end: string; model_name: string; model_digest: string | null;
  evidence_status: string; duration_ms: number; trace: TraceStep[];
  verified_statistics: Counts & { available_documents: number; eligible_documents: number; scored_documents: number;
    mean_sentiment: number | null; mean_confidence: number | null; coverage: number | null;
    minimum_sample: number; unknown_publication_dates: number };
  synthesis: { executive_summary: string; key_findings: Claim[]; sentiment_drivers: Claim[];
    risk_factors: Claim[]; limitations: string[] } | null;
  citations: Record<string, Citation>; mandatory_limitations: string[]; evidence_limitations: string[];
  validation_errors: string[]; attempt_metrics: { generation_tokens_per_second?: number; eval_count?: number }[]
}

export interface RunPage { total: number; runs: RunItem[] }
export interface ReportPage { total: number; reports: ReportItem[] }
export interface NewsPage { total: number; documents: NewsRecord[] }

export function endpoint(path: string, query: Record<string, string | number | boolean | undefined> = {}) {
  const params = new URLSearchParams()
  for (const [key, value] of Object.entries(query)) {
    if (value !== undefined && value !== '') params.set(key, String(value))
  }
  return params.size ? `${path}?${params}` : path
}

export async function request<T>(path: string, options: {method?: 'POST'; signal?: AbortSignal} = {}): Promise<T> {
  const timeout = AbortSignal.timeout(options.method ? 300_000 : 10_000)
  const signal = options.signal ? AbortSignal.any([options.signal, timeout]) : timeout
  let response: Response
  try {
    response = await fetch(`${API_URL}${path}`, { method: options.method, signal, cache: 'no-store' })
  } catch (error) {
    if (options.signal?.aborted) throw error
    if (timeout.aborted) throw new Error('The request timed out. Check the local services and try again.')
    throw new Error('Cannot reach the backend. Check that FastAPI is running locally.')
  }
  if (!response.ok) {
    const body = await response.json().catch(() => null)
    if (typeof body?.detail === 'string') throw new Error(body.detail)
    if (response.status === 422) throw new Error('The backend rejected one or more request parameters. Check the form values.')
    throw new Error(`The backend returned HTTP ${response.status}.`)
  }
  return response.json()
}
