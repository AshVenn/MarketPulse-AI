'use client'

import Link from 'next/link'
import {useSearchParams} from 'next/navigation'
import {useRef, useState, type MouseEvent} from 'react'
import {Copy, FileText, Printer, RotateCw} from 'lucide-react'
import {BrandSymbol} from '@/components/brand'
import {CompanySelect, Empty, FieldSelect, Metric, Notice, PageTitle, Pager, SourceLink, Status, useCompany} from '@/components/shared'
import {Button} from '@/components/ui/button'
import {Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle} from '@/components/ui/dialog'
import {Operation, PageSkeleton} from '@/components/loading'
import {Reveal} from '@/components/motion'
import {Claim, endpoint, Report, ReportPage, request, Run, RunPage} from '@/lib/api'
import {date, dateTime, duration, label, number, officialUrl, percent, period} from '@/lib/presentation'
import {useApi} from '@/lib/use-api'
import {useAnalysisScope} from '@/components/analysis-scope'

const size = 10

function Claims({title, claims, report, open}: {title:string; claims:Claim[];report:Report;open:(id:string,event:MouseEvent<HTMLButtonElement>)=>void}) {
  if (!claims.length) return <section><h3>{title}</h3><p className="muted">None recorded in this synthesis.</p></section>
  return <section><h3>{title}</h3>{claims.map((claim,index)=><p className="finding" key={index}>{claim.text} {claim.citations.map(id=>
    report.citations[id] && <button className="citation-anchor" type="button" key={id} onClick={event=>open(id,event)} aria-label={`Open evidence ${id}`}>{id}</button>)}</p>)}</section>
}

function reportText(report:Report) {
  const statistics=report.verified_statistics
  const synthesis=report.synthesis
  const claims=(heading:string,items:Claim[])=>[heading,...items.map(item=>`${item.text} [${item.citations.join(', ')}]`)]
  return [`${report.company} · ${report.ticker}`,period(report.period_start,report.period_end),`Model ${report.model_name} · Report ${report.report_id}`,
    ...(report.analysis_mode === 'historical' ? [`Historical analysis through ${report.as_of_date} · ${report.datasets.join(', ')}`] : []),
    `Generation ${label(report.generation_status)} · Validation ${label(report.validation_status)} · ${label(report.evidence_status)}`,
    `Verified mean ${number(statistics.mean_sentiment,6)} · ${statistics.scored_documents}/${statistics.eligible_documents} analyzed · ${percent(statistics.coverage)} eligible coverage`,
    ...(synthesis?['Executive summary',synthesis.executive_summary,...claims('Key findings',synthesis.key_findings),...claims('Sentiment drivers',synthesis.sentiment_drivers),...claims('Risk factors',synthesis.risk_factors)]:[]),
    'Evidence and citations',...Object.entries(report.citations).map(([id,item])=>`${id} ${item.title} · ${officialUrl(item.url)||'Source link unavailable'}`),
    'Limitations',...report.mandatory_limitations,...report.evidence_limitations,...(synthesis?.limitations||[])].join('\n')
}

function ReportView({report:r}: {report:Report}) {
  const s = r.verified_statistics
  const [citationId,setCitation]=useState('')
  const [copyStatus,setCopyStatus]=useState('')
  const citationTrigger=useRef<HTMLButtonElement|null>(null)
  const evidence=useApi<Run>(citationId?`/api/agent/runs/${r.run_id}`:null)
  const citation=r.citations[citationId]
  const prediction=evidence.data?.evidence.documents.find(doc=>doc.document_id===citation?.document_id)?.prediction
  function open(id:string,event:MouseEvent<HTMLButtonElement>){citationTrigger.current=event.currentTarget;setCitation(id)}
  async function copy(){try {await navigator.clipboard.writeText(reportText(r));setCopyStatus('Report copied.')} catch {setCopyStatus('Clipboard access is unavailable. Use Print report to save a copy.')}}
  const claimsProps={report:r,open}
  return <Reveal><article className="report-paper" aria-label="Financial intelligence report">
    <section className="report-masthead"><div className="panel-head"><div><span className="report-brandline eyebrow"><BrandSymbol/> Saved intelligence · {r.language==='en'?'English':'Original French'}</span><h2>{r.company} · {r.ticker}</h2><p>{period(r.period_start,r.period_end)}</p></div>
      <div className="row controls"><Button type="button" size="sm" variant="outline" onClick={copy}><Copy size={14}/> Copy report</Button>
      <Button type="button" size="sm" variant="outline" onClick={()=>window.print()}><Printer size={14}/> Print report</Button></div></div>
      <div className="row"><Status value={r.generation_status}/><span>Validation</span><Status value={r.validation_status}/><Status value={r.evidence_status}/>{r.language === 'fr' && <span>Historical · Original French</span>}</div>
      <p className="muted">{r.analysis_mode === 'historical'
        ? `Historical analysis · Reference ${r.as_of_date} · ${r.datasets.join(', ') || 'Imported evidence'}`
        : 'Live-source evidence'}</p>
      <p style={{marginTop:8}}>{r.model_name} · {duration(r.duration_ms)}{r.attempt_metrics.at(-1)?.generation_tokens_per_second != null && ` · ${number(r.attempt_metrics.at(-1)?.generation_tokens_per_second,2)} tokens/s`}</p>
      <div className="row-between"><details><summary>Generation and validation details</summary><div><p className="meta-id">Report {r.report_id}</p>
        {r.model_digest&&<p className="meta-id">Model digest {r.model_digest}</p>}
        <p className="muted">{dateTime(r.created_at)} · {r.attempt_metrics.length} inference {r.attempt_metrics.length===1?'attempt':'attempts'}</p></div></details>
        <Link className="text-link" href={`/agent?ticker=${r.ticker}&run=${r.run_id}`}>View the evidence run</Link></div>
      {copyStatus&&<p role="status" className="muted">{copyStatus}</p>}
    </section>
    {r.evidence_status === 'insufficient_data' && <Notice><strong>Insufficient evidence</strong>{s.scored_documents} analyzed headlines against an indicative threshold of {s.minimum_sample}. The report describes this sample.</Notice>}
    <section className="panel"><div className="panel-head"><div><h2>Verified sentiment indicators</h2><p>Calculated from stored FinBERT results</p></div></div>
      <div className="metrics" style={{marginBottom:8}}><Metric name="Average sentiment" value={number(s.mean_sentiment,6)}/><Metric name="Analyzed / eligible" value={`${s.scored_documents} / ${s.eligible_documents}`}/><Metric name="Eligible coverage" value={percent(s.coverage)}/><Metric name="Mean prediction confidence" value={percent(s.mean_confidence)}/></div>
      <p className="muted">{s.available_documents} available · {s.positive} positive · {s.negative} negative · {s.neutral} neutral · {s.unknown_publication_dates} analyzed titles with unknown publication dates</p>
    </section>
    <div className="report-content">
      <section className="panel prose report-text"><div className="panel-head"><div><h2>Model-generated analysis</h2><p>Automated validation checks structure and references. Assess factual support against each title.</p></div></div>
        {r.synthesis ? <><section><h3>Executive summary</h3><p>{r.synthesis.executive_summary}</p></section>
          <Claims title="Key findings" claims={r.synthesis.key_findings} {...claimsProps}/><Claims title="Sentiment drivers" claims={r.synthesis.sentiment_drivers} {...claimsProps}/><Claims title="Risk factors" claims={r.synthesis.risk_factors} {...claimsProps}/></>
          : <Empty>{r.generation_status === 'skipped' ? 'Synthesis was skipped because the saved run has no usable scored evidence.'
            : r.generation_status === 'unavailable' ? 'Local synthesis is unavailable. Verified statistics and evidence limitations remain available.' : 'There is no validated synthesis for this report.'}</Empty>}
        {r.validation_errors.length > 0 && <ul>{r.validation_errors.map((message,index)=><li className="amber" key={index}>{message}</li>)}</ul>}
      </section>
      <div className="stack">
        <section className="panel"><div className="panel-head"><h2>Evidence and citations</h2></div>
          {Object.keys(r.citations).length ? <div className="citation-list">{Object.entries(r.citations).map(([id,citation])=><div key={id} id={`citation-${id}`}><button type="button" className="citation-anchor" onClick={event=>open(id,event)} aria-label={`Inspect source ${id}`}>{id}</button><div><SourceLink url={citation.url}>{citation.title}</SourceLink>
            <p className="muted">{citation.publisher || label(citation.source)} · {label(citation.source)} · {date(citation.published_at ?? citation.historical?.publication_date ?? null)}</p></div></div>)}</div> : <Empty>No citations were returned.</Empty>}
        </section>
        <section className="panel prose report-limit"><div className="panel-head"><h2>Limitations</h2></div><ul>{[...new Set([...r.mandatory_limitations,...(r.synthesis?.limitations||[])])].map(item=><li key={item}>{item}</li>)}</ul>
          {r.evidence_limitations.length>0&&<details><summary>Saved evidence limitations</summary><div><ul>{[...new Set(r.evidence_limitations)].map(item=><li key={item}>{item}</li>)}</ul></div></details>}</section>
      </div>
    </div>
    <Dialog open={Boolean(citation)} onOpenChange={open=>{if(!open)setCitation('')}}><DialogContent onCloseAutoFocus={event=>{event.preventDefault();citationTrigger.current?.focus()}}>
      <DialogHeader><DialogTitle>Evidence {citationId}</DialogTitle><DialogDescription>Original document attached to the saved report.</DialogDescription></DialogHeader>
      {citation&&<div className="detail-body"><blockquote>{citation.title}</blockquote><p>{citation.publisher||label(citation.source)} · {date(citation.published_at ?? citation.historical?.publication_date ?? null)}</p>
        {citation.historical&&<SourceLink url={citation.historical.dataset_url}>{citation.historical.dataset_name}</SourceLink>}
        <div className="row"><Status value={citation.kind}/>{prediction&&<Status value={prediction.predicted_label}/>}</div>
        {prediction&&<p>Sentiment {number(prediction.sentiment_score,6)} · Confidence {percent(prediction.confidence)}</p>}
        <SourceLink url={citation.url}>Open original source</SourceLink><p className="meta-id">{citation.document_id}</p></div>}
    </DialogContent></Dialog>
  </article></Reveal>
}

export default function Reports() {
  const company = useCompany()
  const scope = useAnalysisScope()
  const query = useSearchParams()
  const [initial,setInitial] = useState(true)
  const [selectedId,setSelectedId] = useState('')
  const [runId,setRunId] = useState('')
  const [language,setLanguage] = useState('en')
  const [offset,setOffset] = useState(0)
  const [revision,setRevision] = useState(0)
  const [busy,setBusy] = useState(false)
  const pending=useRef(false)
  const [confirm,setConfirm]=useState(false)
  const [error,setError] = useState('')
  const [generated,setGenerated] = useState<Report>()
  const {ticker} = company
  const history = useApi<ReportPage>(ticker && scope.ready ? endpoint('/api/reports',{ticker,language,limit:size,offset,...scope.query}) : null, revision)
  const latestValid = useApi<ReportPage>(ticker && scope.ready && language==='en' ? endpoint('/api/reports',{ticker,language:'en',validated:true,limit:1,...scope.query}) : null, revision)
  const runs = useApi<RunPage>(ticker && scope.ready ? endpoint('/api/agent/runs',{ticker,limit:25,...scope.query}) : null)
  const reportId = selectedId || (initial && query.get('report')) || latestValid.data?.reports[0]?.report_id || history.data?.reports[0]?.report_id
  const chosenRun = runId || (initial && query.get('run')) || runs.data?.runs[0]?.run_id || ''
  const saved = useApi<Report>(reportId && reportId !== generated?.report_id ? `/api/reports/${reportId}` : null,revision)
  const report = reportId && generated?.report_id === reportId && generated.ticker === ticker ? generated : saved.data?.ticker === ticker ? saved.data : undefined
  const message = company.companyError || history.error || latestValid.error || runs.error || saved.error || error

  const runOptions=runs.data?.runs.map(item=>({value:item.run_id,label:`${dateTime(item.started_at)} · ${label(item.status)} · ${item.run_id.slice(0,8)}`}))||[]
  if(chosenRun&&!runOptions.some(item=>item.value===chosenRun))runOptions.unshift({value:chosenRun,label:chosenRun})

  async function generate(regenerate=false) {
    if (!chosenRun || pending.current) return
    pending.current=true
    setConfirm(false)
    setBusy(true)
    setError('')
    try {
      const result = await request<Report>(endpoint(`/api/reports/generate/${chosenRun}`,{language:'en',regenerate}),{method:'POST'})
      setGenerated(result)
      setSelectedId(result.report_id)
      setLanguage('en')
      setOffset(0)
      setRevision(value=>value+1)
    } catch (error) { setError((error as Error).message) }
    finally {pending.current=false;setBusy(false) }
  }

  return <>
    <PageTitle title="Intelligence reports" description="Read validated local Qwen3 reports or generate an English report from a saved analysis.">
      <CompanySelect state={{...company,setTicker(value){company.setTicker(value);setInitial(false);setSelectedId('');setRunId('');setOffset(0);setError('')}}} disabled={busy}/>
    </PageTitle>
    {message && <Notice error retry={error?undefined:company.companyError?company.refreshCompanies:()=>window.location.reload()}>{message}</Notice>}
    <section className="panel controls report-controls"><div className="panel-head"><div><h2>Report workspace</h2><p>Choose saved evidence and prepare a local English report.</p></div></div>
      <form onSubmit={event=>{event.preventDefault();void generate()}}>
        <div className="report-selectors"><FieldSelect name="Saved evidence run" value={chosenRun} options={runOptions} onChange={setRunId} disabled={busy||!chosenRun} placeholder="No saved workflow"/>
        <FieldSelect name="Saved report" value={String(reportId||'')} options={[...(reportId&&!history.data?.reports.some(item=>item.report_id===reportId)?[{value:reportId,label:report?`${report.ticker} · ${report.language.toUpperCase()} · ${reportId.slice(0,8)}`:reportId}]:[]),...(history.data?.reports.map(item=>({value:item.report_id,label:`${date(item.created_at)} · ${item.language.toUpperCase()} · ${item.report_id.slice(0,8)}`}))||[])]} onChange={setSelectedId} disabled={busy||!reportId} placeholder="No saved report"/></div>
        <div className="row"><Button type="submit" disabled={busy || !chosenRun}><FileText size={15}/>{busy ? 'Generating locally…' : 'Generate English report'}</Button>
        {report?.run_id===chosenRun&&<Button type="button" variant="outline" disabled={busy} onClick={()=>setConfirm(true)}><RotateCw size={14}/> Regenerate report</Button>}</div>
      </form>
    </section>
    {busy && <Operation title="Generating intelligence from selected evidence" description="The local backend will return a saved report or a newly validated result."/>}
    {busy||saved.loading||company.companyLoading||(!report&&(history.loading||latestValid.loading))?<PageSkeleton kind="report"/>:report?<ReportView key={report.report_id} report={report}/>:<section className="panel"><Empty>No report is available. Select a saved execution and generate an English report.</Empty></section>}
    <section className="panel controls" style={{marginTop:12}}><div className="panel-head"><h2>Report history</h2>
      <FieldSelect name="Report language" value={language} options={[{value:'en',label:'English'},{value:'fr',label:'Historical French'},{value:'',label:'All languages'}]} onChange={value=>{setLanguage(value);setOffset(0);setSelectedId('');setInitial(false)}}/></div>
      {history.data?.reports.length ? <ul className="activity-list">{history.data.reports.map(item=><li className="row-between" style={{padding:'6px 0'}} key={item.report_id}>
        <Button variant="outline" size="sm" onClick={()=>{setSelectedId(item.report_id);window.scrollTo({top:0,behavior:'instant'})}}>{date(item.created_at)} · {item.language==='en'?'English':'French'} · {item.report_id.slice(0,8)}</Button>
        <div className="row"><Status value={item.generation_status}/><Status value={item.validation_status}/></div></li>)}</ul> : <Empty>{history.loading ? 'Loading reports…' : 'No reports match this filter.'}</Empty>}
      <Pager offset={offset} total={history.data?.total || 0} size={size} change={setOffset}/>
    </section>
    <Dialog open={confirm} onOpenChange={setConfirm}><DialogContent><DialogHeader><DialogTitle>Regenerate English report?</DialogTitle><DialogDescription>The local model will create a separate result for this saved evidence run. The current report stays in history.</DialogDescription></DialogHeader>
      <DialogFooter><Button type="button" variant="outline" onClick={()=>setConfirm(false)}>Cancel</Button><Button type="button" onClick={()=>void generate(true)}>Regenerate</Button></DialogFooter></DialogContent></Dialog>
  </>
}
