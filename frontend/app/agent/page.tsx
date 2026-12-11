'use client'

import Link from 'next/link'
import {useSearchParams} from 'next/navigation'
import {useRef, useState, type FormEvent} from 'react'
import {Play} from 'lucide-react'
import {CompanySelect, Empty, FieldSelect, Metric, Notice, PageTitle, Status, useCompany} from '@/components/shared'
import {Trace} from '@/components/trace'
import {Button} from '@/components/ui/button'
import {Input} from '@/components/ui/input'
import {Switch} from '@/components/ui/switch'
import {Operation, PageSkeleton} from '@/components/loading'
import {endpoint, request, Report, ReportPage, Run, RunPage} from '@/lib/api'
import {dateTime, duration, label, percent, period} from '@/lib/presentation'
import {useApi} from '@/lib/use-api'
import {useAnalysisScope} from '@/components/analysis-scope'

export default function Agent() {
  const company = useCompany()
  const scope = useAnalysisScope()
  const initialRun = useSearchParams().get('run') || ''
  const [selection,setSelection] = useState<{ticker:string; id:string}>()
  const [received,setReceived] = useState<Run>()
  const [lookback,setLookback] = useState(45)
  const [limit,setLimit] = useState(25)
  const [mode,setMode] = useState('cached_only')
  const [synthesize,setSynthesize] = useState(false)
  const [busy,setBusy] = useState(false)
  const pending=useRef(false)
  const [failure,setFailure] = useState('')
  const [revision,setRevision] = useState(0)
  const {ticker} = company
  const history = useApi<RunPage>(ticker && scope.ready ? endpoint('/api/agent/runs',{ticker,limit:25,...scope.query}) : null,revision)
  const selected = selection?.ticker === ticker ? selection.id : !selection ? initialRun : ''
  const id = selected || history.data?.runs[0]?.run_id
  const saved = useApi<Run>(id && id !== received?.run_id ? `/api/agent/runs/${id}` : null,revision)
  const run = received && received.run_id === id ? received : saved.data?.ticker === ticker ? saved.data : undefined
  const reportPath=run&&!run.report?endpoint('/api/reports',{ticker,language:'en',run_id:run.run_id,limit:1}):null
  const reports = useApi<ReportPage>(reportPath?`${reportPath}&validated=true`:null,revision)
  const otherReports=useApi<ReportPage>(reports.data?.total===0?reportPath:null,revision)
  const associatedReport = run?.report || reports.data?.reports[0] || otherReports.data?.reports[0]
  const savedReport = useApi<Report>(associatedReport && !run?.report ? `/api/reports/${associatedReport.report_id}` : null,revision)
  const reportDetail = run?.report || savedReport.data
  const q = run?.evidence_quality
  const newScores = run?.trace.reduce((total, step)=>total + (step.output_counts.new_scores ?? 0),0) ?? 0
  const error = company.companyError || history.error || saved.error || reports.error || otherReports.error || savedReport.error || failure
  const runOptions=history.data?.runs.map(item=>({value:item.run_id,label:`${item.ticker} · ${dateTime(item.started_at)} · ${label(item.status)} · ${item.run_id.slice(0,8)}`}))||[]
  if(id&&!runOptions.some(item=>item.value===id))runOptions.unshift({value:id,label:id})

  async function execute(event:FormEvent) {
    event.preventDefault()
    if (pending.current || !ticker || !scope.ready) return
    pending.current=true
    setBusy(true)
    setFailure('')
    try {
      const result = await request<Run>(endpoint(`/api/agent/run/${ticker}`,{
        lookback_days:lookback,max_documents:limit,collection_mode:scope.historical?'cached_only':mode,
        synthesize,language:'en',...scope.query,
      }),{method:'POST'})
      setReceived(result)
      setSelection({ticker,id:result.run_id})
      setRevision(value=>value+1)
    } catch (error) { setFailure((error as Error).message) }
    finally { pending.current=false;setBusy(false) }
  }

  return <>
    <PageTitle title="AI agent" description="Run the rule-based workflow or review a saved execution and its evidence."/>
    {error && <Notice error retry={failure?undefined:company.companyError?company.refreshCompanies:()=>setRevision(value=>value+1)}>{error}{failure&&<p>Review the settings and use Run analysis to retry.</p>}</Notice>}
    <div className="agent-layout"><aside className="agent-config stack"><section className="panel controls"><div className="panel-head"><div><h2>Run configuration</h2><p>Set the evidence window and optional synthesis.</p></div></div>
      <form onSubmit={execute}><div className="form-grid">
        <CompanySelect state={{...company,setTicker(value){company.setTicker(value);setSelection({ticker:value,id:''});setFailure('')}}} disabled={busy}/>
        {!scope.historical && <label className="field"><span>Lookback (days)</span><Input type="number" min={1} max={90} required value={lookback || ''} onChange={event=>setLookback(Number(event.target.value))} disabled={busy}/></label>}
        <label className="field"><span>Maximum documents</span><Input type="number" min={1} max={50} required value={limit || ''} onChange={event=>setLimit(Number(event.target.value))} disabled={busy}/></label>
        {!scope.historical && <FieldSelect name="Collection mode" value={mode} onChange={setMode} disabled={busy} options={[{value:'cached_only',label:'Cached data only'},{value:'automatic',label:'Automatic collection'}]}/>}
      </div><p className="muted">{mode==='cached_only'?'Use stored evidence without external collection.':'Allow bounded collection subject to source availability and rate limits.'}</p>
      <label className="toggle-line"><Switch checked={synthesize} onCheckedChange={setSynthesize} disabled={busy} aria-label="Generate an English intelligence report"/> Generate English report</label>
        <Button type="submit" className="w-full" disabled={busy || !ticker || !scope.ready}><Play size={15}/>{busy ? 'Analysis in progress…' : 'Run analysis'}</Button></form>
    </section>
    <section className="panel controls"><FieldSelect name="Saved execution" value={id||''} options={runOptions} disabled={busy||!id} placeholder={history.loading?'Loading saved runs…':'No saved runs'} onChange={value=>setSelection({ticker,id:value})}/>
      {run&&<p className="muted mt-2">{label(run.request.collection_mode)} · {dateTime(run.started_at)}</p>}</section></aside>
    <div className="agent-results">
    {busy && <Operation title="Analyzing market evidence" description="The backend returns the recorded stages after the workflow completes."/>}
    {run && q ? <>
      <section className="agent-context"><div className="row-between"><h2>{run.evidence.company} execution</h2><Status value={run.status}/></div>
        {run.analysis_mode === 'historical' && <p className="muted"><strong>Historical analysis</strong> · Reference {run.as_of_date} · {run.evidence.sentiment.datasets.join(', ') || 'Imported evidence'} · No external financial collection</p>}
        <p className="muted">{period(run.evidence.period_start,run.evidence.period_end)} · {label(run.request.collection_mode)} · {duration(Date.parse(run.finished_at)-Date.parse(run.started_at))}</p><p className="meta-id">Run {run.run_id}</p></section>
      <div className="metrics"><Metric name="Analyzed documents" value={q.scored_documents} note={`Indicative threshold: ${q.minimum_sample}`}/><Metric name="Eligible coverage" value={percent(q.eligible_document_coverage)}/>
        {run.analysis_mode === 'historical' ? <>
          <Metric name="New predictions" value={newScores}/><Metric name="Reused predictions" value={q.scored_documents-newScores}/>
        </> : <><Metric name="Collection rounds" value={run.collection_rounds.length}/><Metric name="Source failures" value={run.source_failures.length}/></>}</div>
      {run.warnings.length > 0 && <Notice><strong>Evidence and execution warnings</strong><ul>{run.warnings.map(warning=><li key={warning}>{warning}</li>)}</ul></Notice>}
      {run.source_failures.length > 0 && <section className="panel" style={{marginBottom:12}}><h2>Source failures</h2><ul>{run.source_failures.map((item,index)=><li key={index}>{label(item.source)} · {label(item.status)}{item.http_status ? ` · HTTP ${item.http_status}`:''}{item.error ? ` · ${item.error}`:''}{item.retry_after_seconds ? ` · Retry after ${item.retry_after_seconds} s`:''}</li>)}</ul></section>}
      {run.collection_rounds.length > 0 && <section className="panel" style={{marginBottom:12}}><h2>Collection activity</h2>{run.collection_rounds.map(round=><p key={round.number}>Round {round.number} · {label(round.strategy)} · {round.accepted_documents} accepted · {round.sources.map(item=>`${label(item.source)}: ${label(item.status)}`).join(', ')}</p>)}</section>}
      <section className="panel" style={{marginBottom:12}}><div className="panel-head"><div><h2>Execution trace</h2><p>Replay of recorded nodes and conditional decisions.</p></div></div><Trace key={run.run_id} steps={run.trace}/></section>
      <section className="panel"><div className="panel-head"><h2>Intelligence report</h2>{associatedReport && <Link className="text-link" href={`/reports?ticker=${ticker}&report=${associatedReport.report_id}`}>Open report</Link>}</div>
        {associatedReport ? <div className="row">Generation <Status value={associatedReport.generation_status}/> Validation <Status value={associatedReport.validation_status}/></div>
          : <Link className="text-link" href={`/reports?ticker=${ticker}&run=${run.run_id}`}>Generate an English report from this run</Link>}
        {reportDetail?.validation_errors.map((message,index)=><p className="amber" key={index}>{message}</p>)}
        {Boolean(reportDetail?.trace.length) && <div className="stack" style={{marginTop:12}}><h3>Synthesis trace</h3><Trace steps={reportDetail?.trace || []}/></div>}
      </section>
    </> : saved.loading || history.loading || company.companyLoading || busy?<PageSkeleton kind="agent"/>:<Empty>Select a saved execution or run an analysis to see its trace.</Empty>}
    </div></div>
  </>
}
