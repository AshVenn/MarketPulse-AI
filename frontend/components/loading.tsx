'use client'

import {useEffect, useState} from 'react'
import {usePathname} from 'next/navigation'
import {Skeleton} from '@/components/ui/skeleton'
import {BrandSymbol} from '@/components/brand'

type Kind = 'overview'|'news'|'agent'|'report'
const descriptions: Record<Kind,string> = {overview:'Loading market evidence',news:'Loading financial documents',agent:'Loading saved execution',report:'Loading intelligence report'}

export function WorkspaceSkeleton() {
  const path=usePathname()
  return <div className="workspace-loading"><BrandSymbol className="workspace-loading-symbol"/>
    <PageSkeleton kind={path==='/reports'?'report':path==='/news'?'news':path==='/agent'?'agent':'overview'}/></div>
}

export function PageSkeleton({kind}: {kind:Kind}) {
  const row = (index:number) => <Skeleton className="skeleton-line" key={index}/>
  return <div className={`loading-layout loading-${kind}`} data-testid={`${kind}-skeleton`} role="status" aria-label={descriptions[kind]} aria-busy="true">
    <span className="sr-only">{descriptions[kind]}</span>
    <div className="skeleton-head"><Skeleton/><Skeleton/></div>
    {kind === 'news' ? <div className="panel skeleton-table" aria-hidden="true">{Array.from({length:7},(_,i)=><div key={i}>{[0,1,2,3,4].map(row)}</div>)}</div> : <>
      <div className="skeleton-metrics" aria-hidden="true">{[0,1,2,3].map(i=><Skeleton key={i}/>)}</div>
      <div className="skeleton-columns" aria-hidden="true">
        <div className="panel">{kind==='overview' ? <Skeleton className="skeleton-ring"/> : [0,1,2,3,4].map(row)}</div>
        <div className="panel">{[0,1,2,3].map(row)}</div>
      </div>
      {kind==='overview' && <div className="skeleton-columns" aria-hidden="true">{[0,1].map(i=><div className="panel" key={i}>{[0,1,2].map(row)}</div>)}</div>}
    </>}
  </div>
}

export function Operation({title, description}: {title:string;description:string}) {
  const [elapsed,setElapsed] = useState(0)
  useEffect(() => {
    const now = performance.now()
    const timer = window.setInterval(()=>setElapsed(Math.floor((performance.now()-now)/1000)),1000)
    return () => window.clearInterval(timer)
  },[])
  return <div className="operation" role="status" aria-busy="true"><span className="operation-icon"><BrandSymbol/></span>
    <div><strong>{title}</strong><p>{description}</p></div><time aria-label="Elapsed time" aria-live="off">{elapsed}s</time></div>
}
