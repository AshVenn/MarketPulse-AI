'use client'

import Link from 'next/link'
import {ArrowRight, CalendarDays, GitBranch} from 'lucide-react'
import {Pie, PieChart, ResponsiveContainer, Tooltip} from 'recharts'
import {CompanySelect, Empty, Metric, Notice, Status, useCompany} from '@/components/shared'
import {endpoint, Report, ReportPage, Run, RunItem, RunPage, Sentiment} from '@/lib/api'
import {dateTime, duration, label, number, percent, period} from '@/lib/presentation'
import {useApi} from '@/lib/use-api'
import {AnimatedNumber, Reveal} from '@/components/motion'
import {PageSkeleton} from '@/components/loading'
import {Button} from '@/components/ui/button'
import {Progress} from '@/components/ui/progress'
import {useAnalysisScope} from '@/components/analysis-scope'

function Distribution({sentiment}: {sentiment:Sentiment}) {
  const values = [
    {name:'Positive', value:sentiment.label_counts.positive, fill:'var(--chart-positive)'},
    {name:'Negative', value:sentiment.label_counts.negative, fill:'var(--chart-negative)'},
    {name:'Neutral', value:sentiment.label_counts.neutral, fill:'var(--chart-neutral)'},
  ]
  const total = sentiment.scored_documents
  return <section className="panel"><div className="panel-head"><div><h2>Sentiment distribution</h2><p>FinBERT labels for analyzed headlines</p></div></div>
    {total ? <div className="chart-layout"><div className="donut" role="img" aria-label={`${total} analyzed headlines. ${values.map(item=>`${item.value} ${item.name.toLowerCase()}`).join(', ')}.`}>
      <div className="donut-plot" key={values.map(item=>item.value).join('-')}><ResponsiveContainer width="100%" height="100%" initialDimension={{width:190,height:182}}>
      <PieChart accessibilityLayer={false}><Pie data={values} dataKey="value" innerRadius="68%" outerRadius="90%" paddingAngle={2} stroke="var(--card)" isAnimationActive={false}/>
        <Tooltip formatter={value=>`${value} (${percent(Number(value)/total)})`} contentStyle={{background:'var(--popover)',border:'1px solid var(--border)',borderRadius:8,color:'var(--popover-foreground)'}} itemStyle={{color:'var(--popover-foreground)'}}/></PieChart>
    </ResponsiveContainer></div><div className="donut-center" aria-hidden="true"><strong><AnimatedNumber value={total} format={String}/></strong>Analyzed</div></div>
      <div className="legend" aria-label="Sentiment counts">{values.map(item => <div key={item.name}><i className="legend-dot" style={{background:item.fill}}/>
        <span>{item.name}</span><b>{item.value}</b><small>{percent(item.value/total)}</small></div>)}</div></div>
      : <Empty>No analyzed headlines are available for this evidence.</Empty>}
  </section>
}

function ActivityItem({item, current}: {item:RunItem; current?:Run}) {
  const saved=useApi<Run>(current?.run_id===item.run_id?null:`/api/agent/runs/${item.run_id}`)
  const run=current?.run_id===item.run_id?current:saved.data
  return <Link className="text-link" href={`/agent?ticker=${item.ticker}&run=${item.run_id}`}><span><strong>{run?.evidence.company||item.ticker}</strong>
    <small className="activity-meta">{dateTime(item.started_at)} · {duration(Date.parse(item.finished_at)-Date.parse(item.started_at))}{run?` · ${label(run.request.collection_mode)}`:''}</small></span><Status value={item.status}/></Link>
}

export default function Overview() {
  const company = useCompany()
  const scope = useAnalysisScope()
  const ticker = company.ticker
  const history = useApi<RunPage>(ticker && scope.ready ? endpoint('/api/agent/runs', {ticker,limit:5,...scope.query}) : null)
  const reports = useApi<ReportPage>(ticker && scope.ready ? endpoint('/api/reports', {ticker, language:'en', validated:true, limit:1,...scope.query}) : null)
  const reportId = reports.data?.reports[0]?.report_id
  const report = useApi<Report>(reportId ? `/api/reports/${reportId}` : null)
  const analysisId = reports.data?.reports[0]?.run_id || history.data?.runs[0]?.run_id
  const analysis = useApi<Run>(analysisId ? `/api/agent/runs/${analysisId}` : null)
  const stored = useApi<Sentiment>(ticker && scope.ready && history.data && !analysisId
    ? endpoint(`/api/sentiment/${ticker}`,scope.query) : null)
  const run = analysis.data
  const q = run?.evidence_quality
  const s = run?.evidence.sentiment || stored.data
  const known = q ? q.scored_documents - q.scored_without_publication_date : 0
  const r = report.data
  const error = company.companyError || analysis.error || stored.error || history.error || reports.error || report.error
  const loading = company.companyLoading || history.loading || reports.loading || analysis.loading || stored.loading
  const name=company.companies.find(item=>item.ticker===ticker)?.name
  return <>
    <header className="overview-hero"><div><span className="eyebrow">Market overview</span><h1>{name||'Market overview'}{ticker&&<small>{ticker}</small>}</h1>
      {scope.historical && <p className="muted"><strong>Historical analysis</strong>{scope.ready && ` · ${scope.days} UTC days through ${scope.reference}`}{s?.datasets.length ? ` · ${s.datasets.join(', ')}` : ''}</p>}
      {run?<div className="row"><CalendarDays size={15}/><span>Saved analysis · {period(run.evidence.period_start,run.evidence.period_end)}</span><Status value={run.status}/></div>:<p className="muted">Stored financial evidence and sentiment.</p>}</div>
      <div className="overview-controls"><CompanySelect state={company}/>{ticker&&<Button variant="outline" asChild><Link href={`/agent?ticker=${ticker}`}><GitBranch size={15}/> Run analysis</Link></Button>}</div></header>
    {error && <Notice error retry={company.companyError?company.refreshCompanies:()=>window.location.reload()}>{error}</Notice>}
    {q && !q.minimum_sample_reached && <Notice><strong>Insufficient evidence</strong>{q.scored_documents} analyzed headlines against an indicative threshold of {q.minimum_sample}. This is a limited historical sample.</Notice>}
    {!q && s?.scored_documents === 0 && <Notice><strong>Insufficient evidence</strong>No analyzed headlines in the stored data for this company.</Notice>}
    {s ? <Reveal>
      <div className="metrics">
        <section className={`panel metric overview-score ${s.mean_sentiment===null?'missing-score':s.mean_sentiment>=0?'positive-score':''}`}><span>Average sentiment</span><strong className={s.mean_sentiment===null?undefined:s.mean_sentiment<0?'red':'green'} title={s.mean_sentiment?.toString()}>
          {s.mean_sentiment===null?'—':<AnimatedNumber value={s.mean_sentiment} format={value=>number(value,6)}/>}</strong><small>Aggregate FinBERT score · −1 to +1</small></section>
        <Metric name="Available documents" value={q?.available_documents ?? s.total_documents} note="Stored in the selected evidence scope"/>
        <Metric name="Eligible documents" value={s.eligible_documents} note="Qualified for sentiment analysis"/>
        <Metric name="Analyzed documents" value={s.scored_documents} note={`${percent(s.coverage)} eligible coverage · ${percent(s.mean_confidence)} mean prediction confidence`}/>
      </div>
      <div className="overview-main">
        <div className="stack"><Distribution sentiment={s}/>
          <p className="chart-note">{q && q.scored_publication_dates > 0 ? 'This overview summarizes the saved sample for the period.' : 'Sentiment trends are unavailable because publication dates are missing.'}</p></div>
        <section className="panel"><div className="panel-head"><div><h2>Evidence quality</h2><p>Coverage and limitations of the saved sample</p></div></div>
          {q&&<div className="quality-progress">
            <div className="row-between"><span>Analyzed sample / minimum</span><strong>{s.scored_documents} / {q.minimum_sample}</strong></div><Progress aria-label="Sample relative to indicative minimum" value={Math.min(100,s.scored_documents/q.minimum_sample*100)}/>
            <div className="row-between"><span>Eligible coverage</span><strong>{percent(s.coverage)}</strong></div>{s.coverage!==null&&<Progress aria-label="Eligible coverage" value={s.coverage*100}/>}
            <div className="row-between"><span>Known publication dates</span><strong>{known} of {q.scored_documents}</strong></div>{q.scored_documents>0&&<Progress aria-label="Publication-date coverage" value={100*known/q.scored_documents}/>}
          </div>}
          <dl className="data-list">
            <div><dt>Publishers of analyzed headlines</dt><dd>{q?.scored_publishers ?? '—'}</dd></div>
            <div><dt>Context-only documents</dt><dd>{s.context_only_documents}</dd></div>
            <div><dt>Sources represented in evidence</dt><dd>{q?.available_evidence_sources.map(label).join(', ') || '—'}</dd></div>
            <div><dt>Enabled collection sources</dt><dd>{q?.enabled_collection_sources.map(label).join(', ') || '—'}</dd></div>
            {Boolean(q?.sources_with_issues.length) && <div><dt>Sources with recorded issues</dt><dd>{q?.sources_with_issues.map(label).join(', ')}</dd></div>}
          </dl><p className="chart-note">SEC EDGAR context is excluded from sentiment scoring. The sample threshold is a heuristic.</p>
        </section>
      </div>
    </Reveal> : loading?<PageSkeleton kind="overview"/>:!error&&<Empty>No market evidence is available. Open the AI Agent to run a cached analysis.</Empty>}
    {(!loading||s)&&<div className="overview-main">
      <section className="panel report-preview"><div className="panel-head"><div><h2>Latest intelligence report</h2><p>Validated English synthesis</p></div>{r && <Status value={r.validation_status}/>}</div>
        {r?.synthesis ? <div className="stack"><div className="row muted">{r.model_name} <Status value={r.evidence_status}/></div><p className="muted">{period(r.period_start,r.period_end)}</p>
          <p>{r.synthesis.executive_summary}</p><ul>{r.synthesis.key_findings.map((item,index) => <li className="finding" key={index}>{item.text}</li>)}</ul>
          <Link className="text-link row" href={`/reports?ticker=${ticker}&report=${r.report_id}`}>Read full report <ArrowRight size={15}/></Link></div>
          : (reports.loading || report.loading)?<PageSkeleton kind="report"/>:<><Empty>No validated English report is saved for this company.</Empty>
            {ticker && <Link className="text-link" href={`/reports?ticker=${ticker}${analysisId ? `&run=${analysisId}` : ''}`}>Open report generation</Link>}</>}
      </section>
      <section className="panel"><div className="panel-head"><div><h2>Recent agent activity</h2><p>Saved LangGraph executions</p></div></div>
        {history.data?.runs.length ? <div className="activity-list">{history.data.runs.slice(0,4).map(item => <ActivityItem key={item.run_id} item={item} current={run}/>)}</div>
          : <Empty>{history.loading ? 'Loading workflow history…' : 'No saved runs for this company.'}</Empty>}
      </section>
    </div>}
  </>
}
