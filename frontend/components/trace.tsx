'use client'

import {Status} from '@/components/shared'
import {TraceStep} from '@/lib/api'
import {duration, label} from '@/lib/presentation'
import {Activity, ArrowRight, CheckCheck, Database, FileSearch, GitBranch} from 'lucide-react'
import {motion, useReducedMotion} from 'motion/react'

export function Trace({steps}: {steps:TraceStep[]}) {
  const reduced=useReducedMotion()
  const icons={inspect_data:FileSearch,aggregate:Database,assess_evidence:GitBranch,prepare_evidence:CheckCheck}
  return <ol className="trace">{steps.map((step,index)=>{const Icon=icons[step.node as keyof typeof icons]||Activity;return <motion.li key={`${step.node}-${index}`} initial={reduced?false:{opacity:.5,y:5}}
    animate={{opacity:1,y:0}} transition={{duration:reduced?0:.24,delay:reduced?0:Math.min(index*.065,.35)}}>
    <span className="trace-icon"><Icon size={16}/></span><div className="trace-body">
      <div className="row-between"><h3>{label(step.node)}</h3><div className="row"><Status value={step.status}/><span className="meta-id">{duration(step.duration_ms)}</span></div></div>
      <p><ArrowRight size={12} className="inline mr-1"/><strong>{label(step.decision)}</strong> · {step.reason}</p>
      {step.warnings.map((warning,i)=><p key={i} className="amber">{warning}</p>)}
      <details><summary>Recorded details</summary><dl className="data-list muted"><div><dt>Started</dt><dd>{step.started_at}</dd></div><div><dt>Finished</dt><dd>{step.finished_at}</dd></div>
        {Object.keys(step.input_counts||{}).length>0&&<div><dt>Inputs</dt><dd>{Object.entries(step.input_counts).map(([key,value])=>`${label(key)} ${value}`).join(' · ')}</dd></div>}
        {Object.keys(step.output_counts||{}).length>0&&<div><dt>Outputs</dt><dd>{Object.entries(step.output_counts).map(([key,value])=>`${label(key)} ${value}`).join(' · ')}</dd></div>}</dl></details>
    </div></motion.li>})}</ol>
}
