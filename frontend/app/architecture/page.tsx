'use client'

import Link from 'next/link'
import {useEffect, useRef, useState} from 'react'
import {motion, useReducedMotion, useScroll, useTransform} from 'motion/react'
import {ArrowDown, ArrowLeft, ArrowRight, Bot, CheckCheck, Database, FileCheck2, FileSearch, GitBranch, Landmark, ScanText, Workflow} from 'lucide-react'
import {BrandSymbol} from '@/components/brand'
import {Button} from '@/components/ui/button'
import {Progress} from '@/components/ui/progress'
import {Status, SourceLink} from '@/components/shared'
import {API_URL, type Run, type Report} from '@/lib/api'
import {chapters, historicalRun, historicalReport, workflowRoutes} from '@/lib/architecture'
import {duration, label, number, percent, period} from '@/lib/presentation'
import {useApi} from '@/lib/use-api'

const icons = [Landmark, FileSearch, Database, ScanText, GitBranch, Workflow, Bot, CheckCheck, FileCheck2]
const points = [[88,50],[260,50],[432,50],[432,146],[260,146],[88,146],[88,242],[260,242],[432,242]]
const lines = points.slice(1).map(([x,y],i)=> {
  const [a,b]=points[i]
  const direction=x>a?1:-1
  return a===x ? `M${a} ${b+21}V${y-22}` : `M${a+65*direction} ${b}H${x-65*direction}`
})

function TourMap({active, jump}: {active:number; jump:(index:number)=>void}) {
  const reduced = useReducedMotion()
  return <figure className="tour-map" aria-label="Illustrative architecture pipeline">
    <div className="tour-map-head"><div><span className="eyebrow">System map</span><h2>Evidence flow</h2></div><span className="map-tag"><GitBranch size={13}/> Educational diagram</span></div>
    <div className="tour-canvas">
      <svg viewBox="0 0 520 284" className="graph-lines" aria-hidden="true">
        <defs><marker id="flow-arrow" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0l8 4-8 4z" fill="currentColor"/></marker></defs>
        <path className="store-line" d="M432 66 C509 65 504 240 458 240 M432 69 C409 105 346 122 316 145"/>
        {lines.map((path,i)=><path key={path} d={path} className={i<active?'flow-line visited':'flow-line'} markerEnd="url(#flow-arrow)"/>)}
        {active>0 && <motion.path key={`line-${active}`} d={lines[active-1]} className="flow-line active" initial={{pathLength:reduced?1:0}} animate={{pathLength:1}} transition={{duration:reduced?0:.54}}/>}
        {!reduced && active>0 && <circle key={`packet-${active}`} r="3.4" className="map-packet"><animateMotion dur=".65s" fill="freeze" path={lines[active-1]}/></circle>}
      </svg>
      {chapters.map((chapter,index)=>{const Icon=icons[index];const [x,y]=points[index];return <button key={chapter.id} type="button"
        onClick={()=>jump(index)} aria-current={active===index?'step':undefined} title={chapter.title}
        className={`tour-node ${index<active?'visited':''}`} style={{left:`${x/520*100}%`,top:`${y/284*100}%`}}>
        <Icon size={15}/><span>{chapter.short}</span>
      </button>})}
    </div>
    <figcaption><span><i/> Chapter sequence</span><span><i className="dash"/> Shared SQLite access</span></figcaption>
  </figure>
}

function WorkflowExample({run}: {run?:Run}) {
  const [mode,setMode]=useState<keyof typeof workflowRoutes>('cached')
  const recorded = mode==='cached' && run?.request.collection_mode==='cached_only' ? run.trace : undefined
  return <div className="chapter-artifact branch-example">
    <div className="row-between"><strong>Conditional paths</strong><div className="segmented" aria-label="Workflow route examples">
      <button aria-pressed={mode==='cached'} onClick={()=>setMode('cached')}>Cached only</button>
      <button aria-pressed={mode==='automatic'} onClick={()=>setMode('automatic')}>Automatic</button>
    </div></div>
    <div className="branch-boot"><GitBranch size={16}/> Inspect available data</div>
    <div className="branch-split"><span className={mode==='cached'?'route-selected':undefined}>Use stored scores</span><span>Score missing text</span><span className={mode==='automatic'?'route-selected':undefined}>Collect first</span></div>
    <p className="muted">Collection returns to inspection. Evidence assessment can prepare evidence or request a single eligible GDELT follow-up. Synthesis is optional.</p>
    <div className="branch-data"><span className="eyebrow">{recorded?'Recorded Microsoft path':mode==='automatic'?'Possible automatic route':'Possible cached route'}</span>
      <ol>{(recorded?.map(step=>label(step.node)) || workflowRoutes[mode]).map((step,index)=><li key={`${step}-${index}`}><span>{step}</span>{recorded && <small>{duration(recorded[index].duration_ms)}</small>}</li>)}</ol>
    </div>
  </div>
}

function ChapterExample({index,run,report}: {index:number;run?:Run;report?:Report}) {
  const docs = run?.evidence.documents || []
  const headline = docs.find(doc=>doc.prediction)
  const unavailable = <p className="muted">The recorded example is unavailable.</p>
  if(index===4) return <WorkflowExample run={run}/>
  if(index===0) return <div className="chapter-artifact"><div className="flow-chips"><span>Live GDELT and SEC EDGAR</span><ArrowRight/><span>Normalization and SQLite</span></div>
    <div className="flow-chips"><span>Historical dataset import</span><ArrowRight/><span>Normalization and SQLite</span></div>
    <div className="source-pair">{['gdelt','sec_edgar'].map(source=>{
    const doc=docs.find(item=>item.source===source)
    return <div key={source}><span className="eyebrow">{label(source)}</span>{doc ? <SourceLink url={doc.url}>{doc.title}</SourceLink> : unavailable}</div>
    })}</div></div>
  if(index===1) return <div className="chapter-artifact"><div className="flow-chips"><span>Read source</span><ArrowRight/><span>Check relevance</span><ArrowRight/><span>Merge duplicates</span></div>
    <div className="source-pair"><div><strong>Eligible headline</strong><p>{headline?.title || 'No recorded headline available.'}</p></div><div><strong>Official context</strong><p>SEC filing metadata remains traceable and is excluded from sentiment classification.</p></div></div></div>
  if(index===2) return <div className="chapter-artifact entity-list"><span>articles <ArrowRight size={14}/> article_observations</span><span>articles <ArrowRight size={14}/> sentiment_predictions</span><span>agent_runs <ArrowRight size={14}/> reports</span><small>One parent record can have many linked records.</small></div>
  if(index===3) return <div className="chapter-artifact"><code>sentiment = P(positive) − P(negative)</code>{headline?.prediction ? <><p className="chapter-example-title">{headline.title}</p>
    {(['positive','negative','neutral'] as const).map(tone=>{const value=headline.prediction![`probability_${tone}`];return <div className={`probability ${tone}`} key={tone}><span>{label(tone)}</span><Progress aria-label={`${label(tone)} probability`} value={value*100}/><strong>{percent(value)}</strong></div>})}
    <div className="row"><Status value={headline.prediction.predicted_label}/><span>Score {number(headline.prediction.sentiment_score,6)} · Confidence {percent(headline.prediction.confidence)}</span></div></>:unavailable}</div>
  if(index===5) return <div className="chapter-artifact">{run ? <><strong>{period(run.evidence.period_start,run.evidence.period_end)}</strong>
    <p>{run.evidence_quality.available_documents} available · {run.evidence_quality.scored_documents} analyzed · {run.evidence_quality.scored_without_publication_date} analyzed titles without publication dates</p>
    {report && <ul>{Object.entries(report.citations).map(([id,citation])=><li className="citation-sample" key={id}><code>{id}</code><SourceLink url={citation.url}>{citation.title}</SourceLink></li>)}</ul>}</>:unavailable}</div>
  if(index===6) return <div className="chapter-artifact"><div className="flow-chips"><span>Evidence</span><ArrowRight/><span>Ollama</span><ArrowRight/><span>Structured JSON</span></div>
    {report ? <><p><code>{report.model_name}</code> · {duration(report.duration_ms)} recorded workflow duration</p><p className="muted">{number(report.attempt_metrics.at(-1)?.generation_tokens_per_second,2)} tokens/s in this saved experiment.</p></>:unavailable}</div>
  if(index===7) return <div className="chapter-artifact"><div className="flow-chips"><span>Structure</span><span>Citation IDs</span><span>Numerical claims</span><span>One repair if rejected</span></div>
    {report ? <p className="row">Recorded validation <Status value={report.validation_status}/></p>:unavailable}</div>
  return <div className="chapter-artifact">{report?.synthesis ? <><div className="row"><Status value={report.evidence_status}/><Status value={report.validation_status}/></div><p>{report.synthesis.executive_summary}</p>
    <p className="muted">{report.verified_statistics.scored_documents} analyzed · {Object.keys(report.citations).length} cited references · {report.mandatory_limitations.length} mandatory limitations</p></>:unavailable}
    <div className="row"><Link className="text-link" href="/?ticker=MSFT">Open overview</Link>{run&&<Link className="text-link" href={`/agent?ticker=MSFT&run=${run.run_id}`}>Explore agent execution</Link>}
    {report&&<Link className="text-link" href={`/reports?ticker=MSFT&report=${report.report_id}&run=${report.run_id}`}>Read intelligence report</Link>}</div></div>
}

export default function Architecture() {
  const reduced=useReducedMotion()
  const {scrollY}=useScroll()
  const offset=useTransform(scrollY,[0,420],[0,22])
  const [active,setActive]=useState(0)
  const destination=useRef<number|null>(null)
  const run=useApi<Run>(`/api/agent/runs/${historicalRun}`)
  const report=useApi<Report>(`/api/reports/${historicalReport}`)

  useEffect(()=>{
    const elements=chapters.flatMap(chapter=>{const item=document.getElementById(chapter.id);return item?[item]:[]})
    const hashIndex=chapters.findIndex(chapter=>`#${chapter.id}`===window.location.hash)
    const initial = hashIndex>=0 ? requestAnimationFrame(()=>{elements[hashIndex]?.scrollIntoView({block:'start',behavior:'instant'});setActive(hashIndex)}) : null
    const observer=new IntersectionObserver(entries=>{
      const entered=entries.filter(entry=>entry.isIntersecting)
      if(destination.current!==null) {
        if(entered.some(entry=>entry.target===elements[destination.current!])) destination.current=null
        return
      }
      const line=window.innerHeight*.28
      const current=elements.findLastIndex(element=>element.getBoundingClientRect().top<=line)
      if(current>=0) setActive(current)
    },{rootMargin:'-21% 0px -55% 0px'})
    elements.forEach(item=>observer.observe(item))
    const clearDestination=()=>{destination.current=null}
    window.addEventListener('scrollend',clearDestination)
    return()=>{observer.disconnect();window.removeEventListener('scrollend',clearDestination);if(initial!==null)cancelAnimationFrame(initial)}
  },[])

  function jump(index:number) {
    const target=chapters[index]
    if(!target) return
    destination.current=index
    setActive(index)
    window.history.replaceState(null,'',`#${target.id}`)
    document.getElementById(target.id)?.scrollIntoView({behavior:reduced?'instant':'smooth'})
  }

  return <div className="tour" aria-label="Architecture tour">
    <header className="tour-hero">
      <div><span className="eyebrow">Architecture tour</span><h1>From market signals<br/>to intelligence</h1><p>Follow financial evidence through collection, classification, and a locally generated report.</p>
        <Button onClick={()=>jump(0)}>Start exploration <ArrowDown size={16}/></Button></div>
      <motion.div className="tour-hero-art" aria-hidden="true" style={reduced?undefined:{y:offset}}>
        <svg viewBox="0 0 360 185"><path className="hero-grid" d="M0 45h360M0 91h360M0 136h360M45 0v185M90 0v185M135 0v185M180 0v185M225 0v185M270 0v185M315 0v185"/>
          <motion.path d="M5 91h70l10-14 10 28 10-14h18 M237 91h118" className="hero-wave" initial={reduced?false:{pathLength:0}} animate={{pathLength:1}} transition={{duration:reduced?0:.65}}/>
          {[45,315].map(x=><circle key={x} cx={x} cy="91" r="4" className="map-packet"/>)}</svg>
        <BrandSymbol className="tour-brand-symbol"/>
      </motion.div>
    </header>
    <div className="tour-layout">
      <aside className="tour-sticky">
        <TourMap active={active} jump={jump}/>
        <nav className="tour-navigation" aria-label="Architecture chapters"><div className="row-between"><strong>{chapters[active].title}</strong><span>{String(active+1).padStart(2,'0')} / 09</span></div>
          <Progress aria-label="Chapter progress" value={(active+1)/chapters.length*100}/>
          <div className="row-between"><Button variant="ghost" size="sm" disabled={active===0} onClick={()=>jump(active-1)}><ArrowLeft size={15}/> Previous</Button>
            <Button variant="ghost" size="sm" onClick={()=>jump(active===8?0:active+1)}>{active===8?'Restart':'Next'} <ArrowRight size={15}/></Button></div>
        </nav>
      </aside>
      <div className="tour-chapters">
        {(run.error||report.error)&&<p className="example-unavailable" role="status">Saved experimental examples are unavailable. The architecture explanation remains available.</p>}
        {chapters.map((chapter,index)=><section key={chapter.id} id={chapter.id} className="tour-chapter" aria-labelledby={`${chapter.id}-heading`}>
          <span className="eyebrow">Chapter {String(chapter.n).padStart(2,'0')} / 09</span>
          <h2 id={`${chapter.id}-heading`}>{chapter.title}</h2><p className="chapter-description">{chapter.description}</p>
          <dl className="chapter-contract"><div><dt>Input</dt><dd>{chapter.input}</dd></div><div><dt>Processing</dt><dd>{chapter.process}</dd></div><div><dt>Output</dt><dd>{chapter.output}</dd></div></dl>
          <ChapterExample index={index} run={run.data} report={report.data}/>
          <div className="chapter-mobile-controls row-between"><Button variant="outline" size="sm" disabled={index===0} onClick={()=>jump(index-1)}><ArrowLeft size={14}/> Previous chapter</Button>
            <Button variant="outline" size="sm" onClick={()=>jump(index===8?0:index+1)}>{index===8?'Restart tour':'Next chapter'} <ArrowRight size={14}/></Button></div>
          {index===8&&<div className="row"><Button variant="outline" onClick={()=>jump(0)}>Restart architecture tour</Button><a className="text-link" href={`${API_URL}/docs`}>Inspect OpenAPI</a></div>}
        </section>)}
      </div>
    </div>
  </div>
}
