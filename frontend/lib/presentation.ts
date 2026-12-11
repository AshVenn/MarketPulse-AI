const dateFormat = new Intl.DateTimeFormat('en-GB', { day: '2-digit', month: 'short', year: 'numeric', timeZone: 'UTC' })
export const date = (value: string | null) => value ? dateFormat.format(new Date(value)) : 'Unknown publication date'
const dateTimeFormat = new Intl.DateTimeFormat('en-GB', {day:'2-digit', month:'short',year:'numeric', hour:'2-digit',minute:'2-digit',timeZone:'UTC'})
export const dateTime = (value: string) => `${dateTimeFormat.format(new Date(value))} UTC`
export const period = (start: string, end: string) => `${date(start)} – ${date(end)} UTC`
export const number = (value: number | null | undefined, digits = 3) => value == null ? '—' : value.toFixed(digits)
export const percent = (value: number | null) => value == null ? '—' : `${(100 * value).toFixed(value * 100 % 1 ? 1 : 0)}%`
export const duration = (ms: number) => ms < 1000 ? `${ms} ms` : `${(ms / 1000).toFixed(2)} s`
const labels: Record<string, string> = {
  insufficient_data: 'Insufficient evidence', sufficient_data: 'Sufficient evidence', cached_only: 'Cached data only',
  sec_edgar: 'SEC EDGAR', gdelt: 'GDELT', google_news: 'Google News', yahoo_finance: 'Yahoo Finance',
  historical_dataset: 'Historical dataset',
  context_only: 'Context only', scored_headline: 'Analyzed headline', unscored: 'Eligible · Not analyzed', not_run: 'Not run', ok: 'OK',
  inspect_data: 'Inspect available data', collect: 'Collect financial news', analyze_sentiment: 'Analyze sentiment',
  aggregate: 'Aggregate results', assess_evidence: 'Assess evidence quality', collect_follow_up: 'Collect additional evidence',
  prepare_evidence: 'Prepare evidence', persist_evidence: 'Save evidence', generate_synthesis: 'Generate synthesis',
  validate_synthesis: 'Validate synthesis', repair_synthesis: 'Repair synthesis', finalize_report: 'Finalize report',
}
export function label(value: string) {
  return labels[value] || value.replaceAll('_', ' ').replace(/^./, first => first.toUpperCase())
}
export function officialUrl(value: string) {
  try { return ['https:', 'http:'].includes(new URL(value).protocol) ? value : undefined } catch { return undefined }
}
