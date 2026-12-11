'use client'

import {createContext, useContext, useState, type ReactNode} from 'react'
import {FieldSelect} from '@/components/shared'
import {Input} from '@/components/ui/input'

const ScopeContext = createContext<{
  mode: 'live' | 'historical'
  setMode: (mode: 'live' | 'historical') => void
  reference: string
  setReference: (value: string) => void
  days: number
  setDays: (value: number) => void
} | null>(null)

export function AnalysisProvider({children}: {children: ReactNode}) {
  const [mode, setMode] = useState<'live' | 'historical'>('live')
  const [reference, setReference] = useState('')
  const [days, setDays] = useState(30)
  return <ScopeContext.Provider value={{mode, setMode, reference, setReference, days, setDays}}>
    {children}
  </ScopeContext.Provider>
}

export function useAnalysisScope() {
  const state = useContext(ScopeContext)
  if (!state) throw new Error('Analysis scope is unavailable.')
  const historical = state.mode === 'historical'
  // Historical mode is selected interactively after the initial live page loads.
  const ready = !historical || Boolean(state.reference && state.reference < new Date().toISOString().slice(0, 10)
                                      && state.days >= 1 && state.days <= 90)
  return {
    ...state, historical, ready,
    key: historical ? `historical:${state.reference}:${state.days}` : 'live',
    query: historical
      ? {analysis_mode: state.mode, as_of_date: state.reference, lookback_days: state.days}
      : {analysis_mode: state.mode},
  }
}

export function AnalysisScopeControls() {
  const scope = useAnalysisScope()
  return <section className="panel controls mb-4" aria-label="Analysis scope">
    <div className="flex flex-wrap items-end gap-3">
      <FieldSelect name="Analysis mode" value={scope.mode} options={[
        {value:'live',label:'Live'}, {value:'historical',label:'Historical'},
      ]} onChange={value=>scope.setMode(value === 'historical' ? 'historical' : 'live')}/>
      {scope.historical && <>
        <label className="field"><span>Historical reference date (UTC)</span><Input type="date"
          value={scope.reference} onChange={event=>scope.setReference(event.target.value)}/></label>
        <label className="field"><span>Historical lookback (days)</span><Input type="number" className="w-28"
          min={1} max={90} value={scope.days || ''} onChange={event=>scope.setDays(Number(event.target.value))}/></label>
      </>}
    </div>
    {scope.historical && <p className="muted mt-2">Imported dataset evidence · Cached only.
      {scope.ready ? ' The reference day is included.' : ' Choose a past date and a lookback of 1 to 90 days.'}
      {' The Webz.io demo snapshot uses November 7–December 6, 2026 UTC.'}</p>}
  </section>
}
