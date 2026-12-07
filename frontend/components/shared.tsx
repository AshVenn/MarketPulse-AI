'use client'

import {AlertCircle, ArrowUpRight, Check, ChevronsUpDown, ChevronLeft, ChevronRight, Inbox} from 'lucide-react'
import {useSearchParams} from 'next/navigation'
import {useState} from 'react'
import {useApi} from '@/lib/use-api'
import {Company} from '@/lib/api'
import {label, officialUrl} from '@/lib/presentation'
import {Button} from '@/components/ui/button'
import {Badge} from '@/components/ui/badge'
import {Alert} from '@/components/ui/alert'
import {Popover, PopoverContent, PopoverTrigger} from '@/components/ui/popover'
import {Command, CommandEmpty, CommandGroup, CommandInput, CommandItem, CommandList} from '@/components/ui/command'
import {Select, SelectContent, SelectItem, SelectTrigger, SelectValue} from '@/components/ui/select'

export function useCompany() {
  const initial = useSearchParams().get('ticker')?.toUpperCase() || 'MSFT'
  const [selection, setTicker] = useState('')
  const [revision,refresh] = useState(0)
  const companies = useApi<Company[]>('/api/companies',revision)
  const ticker = companies.data?.some(company => company.ticker === (selection || initial))
    ? selection || initial : companies.data?.[0]?.ticker || ''
  return {ticker, setTicker: (value:string) => setTicker(value), companies: companies.data || [],
    companyError: companies.error, companyLoading: companies.loading, refreshCompanies:()=>refresh(value=>value+1)}
}

export function CompanySelect({state, disabled}: {state: ReturnType<typeof useCompany>; disabled?: boolean}) {
  const [open,setOpen]=useState(false)
  const selected=state.companies.find(company=>company.ticker===state.ticker)
  return <div className="field"><span>Company</span><Popover open={open} onOpenChange={setOpen}>
    <PopoverTrigger asChild><Button className="company-trigger" variant="outline" type="button" role="combobox" aria-label="Company" aria-expanded={open} disabled={disabled||!state.companies.length}>
      <span>{selected?`${selected.name} · ${selected.ticker}`:state.companyLoading?'Loading companies…':'No companies available'}</span><ChevronsUpDown size={14}/></Button></PopoverTrigger>
    <PopoverContent align="start" className="company-menu"><Command><CommandInput placeholder="Search name or ticker"/><CommandList><CommandEmpty>No matching company.</CommandEmpty><CommandGroup>
      {state.companies.map(company=><CommandItem key={company.ticker} value={`${company.name} ${company.ticker}`} onSelect={()=>{state.setTicker(company.ticker);setOpen(false)}}>
        <span>{company.name} · {company.ticker}</span>{company.ticker===state.ticker&&<Check className="ml-auto" size={14}/>}
      </CommandItem>)}
    </CommandGroup></CommandList></Command></PopoverContent>
  </Popover></div>
}

export function FieldSelect({name,value,options,onChange,disabled,placeholder}: {name:string;value:string;options:{value:string;label:string}[];onChange:(value:string)=>void;disabled?:boolean;placeholder?:string}) {
  return <div className="field"><span>{name}</span><Select value={value|| (options.some(option=>!option.value)?'__all':undefined)} onValueChange={item=>onChange(item==='__all'?'':item)} disabled={disabled}>
    <SelectTrigger aria-label={name}><SelectValue placeholder={placeholder}/></SelectTrigger>
    <SelectContent position="popper" className="select-options">{options.map(option=><SelectItem key={option.value||'__all'} value={option.value||'__all'}>{option.label}</SelectItem>)}</SelectContent>
  </Select></div>
}

export function PageTitle({title, description, children}: {title:string; description:string; children?:React.ReactNode}) {
  return <div className="page-heading"><div><h1>{title}</h1><p>{description}</p></div>{children}</div>
}

export function Notice({children, error = false, retry}: {children: React.ReactNode; error?: boolean; retry?:()=>void}) {
  return <Alert className={`notice ${error ? 'danger' : ''}`} role={error ? 'alert' : 'status'}><AlertCircle size={18}/><div>{children}
    {retry&&<Button size="sm" type="button" variant="outline" className="mt-2" onClick={retry}>Retry</Button>}</div></Alert>
}

export function Status({value}: {value:string}) {
  const tone = ['insufficient_data','partial','skipped','unavailable','not_run'].includes(value) ? 'amber'
    : ['passed','completed','positive','ok','generated','sufficient_data'].includes(value) ? 'green'
      : ['negative','failed','error'].includes(value) ? 'red' : 'neutral'
  return <Badge variant="outline" className={`status ${tone}`}>{label(value)}</Badge>
}

export function Metric({name, value, note, tone}: {name:string;value:string|number;note?:string;tone?:string}) {
  return <section className="panel metric"><span>{name}</span><strong className={tone}>{value}</strong>{note && <small>{note}</small>}</section>
}

export function Empty({children}: {children: React.ReactNode}) { return <div className="empty"><Inbox size={19} aria-hidden="true"/>{children}</div> }

export function Pager({offset,total,size,change}: {offset:number;total:number;size:number;change:(offset:number)=>void}) {
  if (!total) return null
  return <div className="pager"><span>{offset + 1}–{Math.min(total,offset + size)} of {total}</span><div>
    <Button aria-label="Previous page" variant="outline" size="icon-sm" disabled={offset === 0} onClick={() => change(Math.max(0, offset - size))}><ChevronLeft/></Button>
    <Button aria-label="Next page" variant="outline" size="icon-sm" disabled={offset + size >= total} onClick={() => change(offset + size)}><ChevronRight/></Button>
  </div></div>
}

export function SourceLink({url, children}: {url:string; children:React.ReactNode}) {
  const href = officialUrl(url)
  return href ? <a className="source-link" href={href} target="_blank" rel="noopener noreferrer">{children}<ArrowUpRight size={14}/></a> : <span>{children}</span>
}
