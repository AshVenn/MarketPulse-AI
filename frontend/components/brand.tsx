import {cn} from '@/lib/utils'

export function BrandLogo() {
  return <span className="brand-logo" aria-hidden="true">
    <span className="brand-wordmark"/>
    <BrandSymbol className="brand-rail-symbol"/>
  </span>
}

export function BrandSymbol({className}: {className?: string}) {
  return <span className={cn('brand-symbol',className)} aria-hidden="true"/>
}
