'use client'

import {useRef, useState} from 'react'
import {ArrowUpRight, Search, SlidersHorizontal} from 'lucide-react'
import {CompanySelect, Empty, FieldSelect, Notice, PageTitle, Pager, SourceLink, Status, useCompany} from '@/components/shared'
import {PageSkeleton} from '@/components/loading'
import {Button} from '@/components/ui/button'
import {Input} from '@/components/ui/input'
import {Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle} from '@/components/ui/sheet'
import {Table, TableBody, TableCell, TableHead, TableHeader, TableRow} from '@/components/ui/table'
import {Progress} from '@/components/ui/progress'
import {endpoint, type NewsPage, type NewsRecord} from '@/lib/api'
import {date, dateTime, label, number, percent} from '@/lib/presentation'
import {useApi} from '@/lib/use-api'
import {useAnalysisScope} from '@/components/analysis-scope'

const size=20
const sourceOptions=[{value:'',label:'All sources'},...['gdelt','sec_edgar','google_news','yahoo_finance'].map(value=>({value,label:label(value)}))]
const labelOptions=[{value:'',label:'Any sentiment'},...['positive','negative','neutral'].map(value=>({value,label:label(value)}))]
const statusOptions=[{value:'',label:'All documents'},{value:'scored',label:'Eligible · Analyzed'},{value:'unscored',label:'Eligible · Not analyzed'},{value:'context_only',label:'Context only'},{value:'failed',label:'Prediction unavailable'}]

function DocumentDetail({record, close, restoreFocus}: {record:NewsRecord|null;close:()=>void;restoreFocus:()=>void}) {
  const doc=record?.document
  const prediction=record?.prediction
  return <Sheet open={Boolean(doc)} onOpenChange={open=>{if(!open)close()}}><SheetContent className="overflow-y-auto px-6 pb-6 sm:max-w-lg" onCloseAutoFocus={event=>{event.preventDefault();restoreFocus()}}>
    <SheetHeader className="px-0"><SheetTitle>Evidence details</SheetTitle><SheetDescription>Stored document, classification and source provenance.</SheetDescription></SheetHeader>
    {doc&&<div className="detail-body"><blockquote>{doc.title}</blockquote><div className="row"><Status value={prediction?.predicted_label||record.status}/><SourceLink url={doc.url}>Open original source</SourceLink></div>
      <dl className="data-list"><div><dt>Publisher</dt><dd>{doc.publisher||'Unavailable'}</dd></div><div><dt>Collection channel</dt><dd>{label(doc.source)}</dd></div>
      <div><dt>Published</dt><dd>{doc.published_at?dateTime(doc.published_at):date(doc.historical?.publication_date ?? null)}</dd></div><div><dt>{doc.historical?'Imported':'Collected'}</dt><dd>{dateTime(doc.collected_at)}</dd></div>
      {doc.historical&&<div><dt>Dataset</dt><dd><SourceLink url={doc.historical.dataset_url}>{doc.historical.dataset_name}</SourceLink> · {doc.historical.external_id}</dd></div>}
      {doc.source_seen_at&&<div><dt>Observed by source</dt><dd>{dateTime(doc.source_seen_at)}</dd></div>}
      <div><dt>Sentiment eligibility</dt><dd>{doc.sentiment_eligible?'Eligible':'Context only'}</dd></div></dl>
      {prediction&&<section><h3>FinBERT prediction</h3>{(['positive','negative','neutral'] as const).map(tone=>{const value=prediction[`probability_${tone}`];return <div className={`probability ${tone}`} key={tone}><span>{label(tone)}</span><Progress aria-label={`${label(tone)} probability`} value={value*100}/><strong>{percent(value)}</strong></div>})}
        <p>Exact score {prediction.sentiment_score} · Confidence {percent(prediction.confidence)}</p></section>}
      {doc.provenance.length>0&&<section><h3>Source observations</h3><ul>{doc.provenance.map((item,i)=><li key={`${item.url}-${i}`}><SourceLink url={item.url}>{label(item.source)}{item.publisher?` · ${item.publisher}`:''}</SourceLink></li>)}</ul></section>}
      <p className="meta-id">Document {doc.id}</p></div>}
  </SheetContent></Sheet>
}

export default function MarketNews() {
  const company=useCompany()
  const scope=useAnalysisScope()
  const [source,setSource]=useState('')
  const [status,setStatus]=useState('')
  const [sentiment,setSentiment]=useState('')
  const [search,setSearch]=useState('')
  const [offset,setOffset]=useState(0)
  const [revision,refresh]=useState(0)
  const [record,setRecord]=useState<NewsRecord|null>(null)
  const detailTrigger=useRef<HTMLButtonElement|null>(null)
  const {ticker}=company
  const page=useApi<NewsPage>(ticker&&scope.ready?endpoint(`/api/sentiment/${ticker}/documents`,{
    source:scope.historical?'historical_dataset':source,status,label:sentiment,limit:size,offset,...scope.query,
  }):null,revision)
  const rows=page.data?.documents.filter(row=>row.document.title.toLowerCase().includes(search.trim().toLowerCase()))||[]
  const error=company.companyError||page.error
  const loading=company.companyLoading||page.loading
  const filtered=Boolean(source||status||sentiment||search)
  function clear(){setSource('');setStatus('');setSentiment('');setSearch('');setOffset(0)}

  return <>
    <PageTitle title="Market news" description="Explore stored headlines, their sources and the FinBERT evidence behind each classification."/>
    {error&&<Notice error retry={company.companyError?company.refreshCompanies:()=>refresh(value=>value+1)}>{error}</Notice>}
    <section className="panel news-table"><div className="panel-head"><div><h2>Evidence library</h2><p>{page.data?`${page.data.total} stored documents match the selected filters.`:'Filter the available documents by their stored attributes.'}</p></div>
      {filtered&&<Button type="button" size="sm" variant="ghost" onClick={clear}><SlidersHorizontal size={14}/> Clear filters</Button>}</div>
      <div className="news-toolbar controls"><CompanySelect state={{...company,setTicker(value){company.setTicker(value);setOffset(0)}}}/>
        {scope.historical ? <p className="muted">Source: Historical dataset</p>
          : <FieldSelect name="Collection source" value={source} options={sourceOptions} onChange={value=>{setSource(value);setOffset(0)}}/>}
        <FieldSelect name="Sentiment" value={sentiment} options={labelOptions} onChange={value=>{setSentiment(value);setOffset(0)}}/>
        <FieldSelect name="Eligibility and analysis" value={status} options={statusOptions} onChange={value=>{setStatus(value);setOffset(0)}}/>
        <label className="field news-search"><span>Search this page</span><Search size={15}/><Input type="search" placeholder="Search headlines" value={search} onChange={event=>setSearch(event.target.value)}/></label>
      </div>
      {loading?<PageSkeleton kind="news"/>:rows.length?<Table><TableHeader><TableRow><TableHead>Headline</TableHead><TableHead>Channel</TableHead><TableHead>Published / collected</TableHead><TableHead>Eligibility / sentiment</TableHead><TableHead>Score / confidence</TableHead></TableRow></TableHeader>
        <TableBody>{rows.map(row=>{const {document:doc,prediction,status:state,error:failure}=row;return <TableRow key={doc.id}>
          <TableCell className="headline-cell"><button className="text-link block text-left" onClick={event=>{detailTrigger.current=event.currentTarget;setRecord(row)}}>{doc.title} <ArrowUpRight className="inline" size={13}/></button><div className="muted">{doc.publisher||'Publisher unavailable'} · <SourceLink url={doc.url}>Original source</SourceLink></div></TableCell>
          <TableCell>{label(doc.source)}{doc.historical&&<div className="muted">{doc.historical.dataset_name}</div>}</TableCell><TableCell><span>{date(doc.published_at ?? doc.historical?.publication_date ?? null)}</span><div className="muted">{doc.historical?'Imported':'Collected'} {date(doc.collected_at)} UTC</div></TableCell>
          <TableCell>{prediction?<><Status value={prediction.predicted_label}/><div className="muted">Eligible · Analyzed</div></>:state==='failed'?'Prediction unavailable':label(state)}{failure&&<div className="muted">{failure}</div>}</TableCell>
          <TableCell className="tabular-nums">{number(prediction?.sentiment_score,6)}<div className="muted">{percent(prediction?.confidence??null)}</div></TableCell>
        </TableRow>})}</TableBody></Table>:<Empty>{error?'Stored documents could not be loaded.':filtered?'No documents match these filters. Clear the filters to broaden this view.':scope.historical?'No imported headlines match this company and historical window.':'There are no stored headlines for this company. A permitted collection can be requested in AI Agent.'}</Empty>}
      <Pager offset={offset} change={setOffset} total={page.data?.total||0} size={size}/>
    </section><DocumentDetail record={record} close={()=>setRecord(null)} restoreFocus={()=>detailTrigger.current?.focus()}/>
  </>
}
